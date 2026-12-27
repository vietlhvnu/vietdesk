// Which framebuffers a CRTC scans out right now, asked over the fd of an open libdrmtap context with
// the kernel's read-only KMS calls. They change with every flip of the compositor, and asking costs a
// few microseconds, so the capture can wait for a new picture instead of for a timer.

use hbb_common::libc;
use std::io;
use std::os::fd::RawFd;

/// More non-cursor planes than this on one CRTC and its flips are not followed.
pub const MAX_PLANES: usize = 8;

/// The framebuffer id of each watched plane, 0 for one that is dark or lights another CRTC.
pub type Scanout = [u32; MAX_PLANES];

/// The parts of include/uapi/drm/drm_mode.h this file uses, unread fields included.
#[allow(dead_code)]
mod uapi {
    #[repr(C)]
    #[derive(Default)]
    pub struct CardRes {
        pub fb_id_ptr: u64,
        pub crtc_id_ptr: u64,
        pub connector_id_ptr: u64,
        pub encoder_id_ptr: u64,
        pub count_fbs: u32,
        pub count_crtcs: u32,
        pub count_connectors: u32,
        pub count_encoders: u32,
        pub min_width: u32,
        pub max_width: u32,
        pub min_height: u32,
        pub max_height: u32,
    }

    #[repr(C)]
    #[derive(Default)]
    pub struct PlaneRes {
        pub plane_id_ptr: u64,
        pub count_planes: u32,
    }

    #[repr(C)]
    #[derive(Default)]
    pub struct Plane {
        pub plane_id: u32,
        pub crtc_id: u32,
        pub fb_id: u32,
        pub possible_crtcs: u32,
        pub gamma_size: u32,
        pub count_format_types: u32,
        pub format_type_ptr: u64,
    }

    #[repr(C)]
    #[derive(Default)]
    pub struct ObjProperties {
        pub props_ptr: u64,
        pub prop_values_ptr: u64,
        pub count_props: u32,
        pub obj_id: u32,
        pub obj_type: u32,
    }

    #[repr(C)]
    #[derive(Default)]
    pub struct Property {
        pub values_ptr: u64,
        pub enum_blob_ptr: u64,
        pub prop_id: u32,
        pub flags: u32,
        pub name: [u8; 32],
        pub count_values: u32,
        pub count_enum_blobs: u32,
    }

    pub const OBJECT_PLANE: u32 = 0xeeee_eeee;
    pub const PLANE_TYPE_PRIMARY: u64 = 1;
    pub const PLANE_TYPE_CURSOR: u64 = 2;

    const fn request<T>(nr: u8) -> u64 {
        // _IOWR('d', nr, T)
        (3 << 30) | ((std::mem::size_of::<T>() as u64) << 16) | ((b'd' as u64) << 8) | nr as u64
    }

    /// Struct types and their call numbers belong together: the kernel copies as many bytes as the
    /// number says, so a pair is written once, here.
    pub trait Call: Default {
        const REQUEST: u64;
    }
    impl Call for CardRes {
        const REQUEST: u64 = request::<Self>(0xA0);
    }
    impl Call for Property {
        const REQUEST: u64 = request::<Self>(0xAA);
    }
    impl Call for PlaneRes {
        const REQUEST: u64 = request::<Self>(0xB5);
    }
    impl Call for Plane {
        const REQUEST: u64 = request::<Self>(0xB6);
    }
    impl Call for ObjProperties {
        const REQUEST: u64 = request::<Self>(0xB9);
    }
}
use uapi::*;

/// # Safety
/// Every non-zero pointer field of `arg` must lead to as many writable elements as its count says.
unsafe fn call<T: Call>(fd: RawFd, arg: &mut T) -> io::Result<()> {
    loop {
        if libc::ioctl(fd, T::REQUEST as _, arg as *mut T) == 0 {
            return Ok(());
        }
        let err = io::Error::last_os_error();
        // What libdrm's drmIoctl retries.
        if !matches!(err.raw_os_error(), Some(libc::EINTR) | Some(libc::EAGAIN)) {
            return Err(err);
        }
    }
}

fn crtcs(fd: RawFd) -> io::Result<Vec<u32>> {
    let mut res = CardRes::default();
    // SAFETY: no pointers yet; the kernel only fills the counts.
    unsafe { call(fd, &mut res)? };
    let mut ids = vec![0u32; res.count_crtcs as usize];
    let mut res = CardRes {
        crtc_id_ptr: ids.as_mut_ptr() as u64,
        count_crtcs: ids.len() as u32,
        ..Default::default()
    };
    // SAFETY: `ids` holds `count_crtcs` elements; every other list has a zero count.
    unsafe { call(fd, &mut res)? };
    ids.truncate(res.count_crtcs as usize);
    Ok(ids)
}

fn planes(fd: RawFd) -> io::Result<Vec<u32>> {
    let mut res = PlaneRes::default();
    // SAFETY: no pointer yet; the kernel only fills the count.
    unsafe { call(fd, &mut res)? };
    let mut ids = vec![0u32; res.count_planes as usize];
    res.plane_id_ptr = ids.as_mut_ptr() as u64;
    // SAFETY: `ids` holds `count_planes` elements.
    unsafe { call(fd, &mut res)? };
    ids.truncate(res.count_planes as usize);
    Ok(ids)
}

fn plane(fd: RawFd, plane_id: u32) -> io::Result<Plane> {
    let mut p = Plane {
        plane_id,
        ..Default::default()
    };
    // SAFETY: no format list is asked for.
    unsafe { call(fd, &mut p)? };
    Ok(p)
}

/// `(property id, value)` of every property of a plane.
fn plane_properties(fd: RawFd, plane_id: u32) -> io::Result<Vec<(u32, u64)>> {
    let mut arg = ObjProperties {
        obj_id: plane_id,
        obj_type: OBJECT_PLANE,
        ..Default::default()
    };
    // SAFETY: no pointers yet; the kernel only fills the count.
    unsafe { call(fd, &mut arg)? };
    let n = arg.count_props as usize;
    let (mut ids, mut values) = (vec![0u32; n], vec![0u64; n]);
    arg.props_ptr = ids.as_mut_ptr() as u64;
    arg.prop_values_ptr = values.as_mut_ptr() as u64;
    // SAFETY: both lists hold `count_props` elements.
    unsafe { call(fd, &mut arg)? };
    ids.truncate(arg.count_props as usize);
    Ok(ids.into_iter().zip(values).collect())
}

fn is_named(fd: RawFd, prop_id: u32, name: &[u8]) -> bool {
    let mut p = Property {
        prop_id,
        ..Default::default()
    };
    // SAFETY: neither the values nor the enum names are asked for.
    if unsafe { call(fd, &mut p) }.is_err() {
        return false;
    }
    let end = p.name.iter().position(|&b| b == 0).unwrap_or(p.name.len());
    &p.name[..end] == name
}

/// Of `planes`, each an `(id, possible_crtcs, type)`, the ones that can show a picture on the CRTC of
/// `bit`. A cursor plane is left out: it changes with the pointer shape, which has its own path.
/// `None` for more than MAX_PLANES, and for no primary plane among them: the kernel does not tell of
/// those to a client that has not asked for universal planes.
fn picture_planes(planes: &[(u32, u32, u64)], bit: u32) -> Option<Vec<u32>> {
    let here = || planes.iter().filter(|p| p.1 & bit != 0);
    let ids: Vec<u32> = here()
        .filter(|p| p.2 != PLANE_TYPE_CURSOR)
        .map(|p| p.0)
        .collect();
    (ids.len() <= MAX_PLANES && here().any(|p| p.2 == PLANE_TYPE_PRIMARY)).then_some(ids)
}

/// The framebuffer a plane shows on a CRTC, 0 while it lights another one.
fn shown_on(crtc_id: u32, p: &Plane) -> u32 {
    if p.crtc_id == crtc_id {
        p.fb_id
    } else {
        0
    }
}

/// The planes that show a picture on one CRTC.
pub struct PlaneWatch {
    crtc_id: u32,
    planes: Vec<u32>,
}

impl PlaneWatch {
    /// `None` when the kernel does not tell all of it, or `picture_planes` has none. The set of planes
    /// of a device never changes, so this is asked once.
    pub fn new(fd: RawFd, crtc_id: u32) -> Option<Self> {
        let index = crtcs(fd).ok()?.iter().position(|&id| id == crtc_id)?;
        let bit = 1u32.checked_shl(index as u32)?;
        // One property object serves every plane of the device.
        let mut type_id = None;
        let mut all = Vec::new();
        for id in planes(fd).ok()? {
            let props = plane_properties(fd, id).ok()?;
            let type_id = match type_id {
                Some(id) => id,
                None => {
                    let named = props.iter().find(|&&(prop, _)| is_named(fd, prop, b"type"))?;
                    *type_id.insert(named.0)
                }
            };
            let (_, kind) = *props.iter().find(|&&(prop, _)| prop == type_id)?;
            all.push((id, plane(fd, id).ok()?.possible_crtcs, kind));
        }
        Some(Self {
            crtc_id,
            planes: picture_planes(&all, bit)?,
        })
    }

    /// What the CRTC scans out as of its last commit, which can be a picture the GPU has yet to
    /// finish and the panel has yet to show.
    pub fn scanout(&self, fd: RawFd) -> Option<Scanout> {
        let mut out = Scanout::default();
        for (slot, &id) in out.iter_mut().zip(&self.planes) {
            *slot = shown_on(self.crtc_id, &plane(fd, id).ok()?);
        }
        Some(out)
    }
}

#[cfg(test)]
mod drm_watch_tests {
    use super::*;
    use std::os::fd::AsRawFd;

    /// The numbers of the kernel headers, which fold in the size of every struct above.
    #[test]
    fn the_calls_are_the_ones_of_the_kernel_headers() {
        assert_eq!(CardRes::REQUEST, 0xc040_64a0);
        assert_eq!(Property::REQUEST, 0xc040_64aa);
        assert_eq!(PlaneRes::REQUEST, 0xc010_64b5);
        assert_eq!(Plane::REQUEST, 0xc020_64b6);
        assert_eq!(ObjProperties::REQUEST, 0xc020_64b9);
    }

    #[test]
    fn the_planes_of_the_crtc_are_watched_without_its_cursor() {
        // As on i915, every CRTC has planes of its own. Type 0 is an overlay.
        let all = [(31, 1, 1), (40, 1, 0), (90, 1, 2), (131, 2, 1), (140, 2, 0), (190, 2, 2)];
        assert_eq!(picture_planes(&all, 1), Some(vec![31, 40]));
        assert_eq!(picture_planes(&all, 2), Some(vec![131, 140]));
        assert_eq!(picture_planes(&all, 4), None, "no plane lights this one");
        assert_eq!(picture_planes(&all[1..3], 1), None, "no primary plane");
        let many: Vec<_> = (0..=MAX_PLANES as u32).map(|id| (id, 1, 1)).collect();
        assert_eq!(picture_planes(&many, 1), None);
        assert_eq!(picture_planes(&many[1..], 1).unwrap().len(), MAX_PLANES);
    }

    #[test]
    fn a_plane_that_lights_another_crtc_shows_nothing_here() {
        let p = Plane {
            crtc_id: 150,
            fb_id: 7,
            ..Default::default()
        };
        assert_eq!(shown_on(150, &p), 7);
        assert_eq!(shown_on(190, &p), 0);
    }

    #[test]
    fn a_file_that_is_no_card_is_not_watched() {
        let f = std::fs::File::open("/dev/null").unwrap();
        assert!(PlaneWatch::new(f.as_raw_fd(), 1).is_none());
        let w = PlaneWatch {
            crtc_id: 1,
            planes: vec![1],
        };
        assert!(w.scanout(f.as_raw_fd()).is_none());
    }

    /// By hand on a machine with a running compositor and something moving on screen:
    /// `DRM_CARD=/dev/dri/card1 DRM_CRTC=150 cargo test -p scrap ... -- --ignored --nocapture`
    #[test]
    #[ignore]
    fn the_flips_of_a_real_card() {
        let card = std::env::var("DRM_CARD").unwrap();
        let crtc = std::env::var("DRM_CRTC").unwrap().parse().unwrap();
        let f = std::fs::OpenOptions::new()
            .read(true)
            .write(true)
            .open(card)
            .unwrap();
        let fd = f.as_raw_fd();
        // DRM_IOCTL_SET_CLIENT_CAP, universal planes: libdrmtap has set it on the fd it opens.
        let mut cap = [2u64, 1u64];
        // SAFETY: a drm_set_client_cap is these two numbers.
        assert_eq!(
            unsafe { libc::ioctl(fd, 0x4010_640d as _, cap.as_mut_ptr()) },
            0
        );
        let w = PlaneWatch::new(fd, crtc).expect("planes");
        println!("crtc {crtc}: planes {:?}, on screen {:?}", w.planes, w.scanout(fd));
        let start = std::time::Instant::now();
        let (mut last, mut flips, mut looks) = (w.scanout(fd), 0, 0);
        let mut asking = std::time::Duration::ZERO;
        while start.elapsed() < std::time::Duration::from_secs(5) {
            let t = std::time::Instant::now();
            let now = w.scanout(fd);
            asking += t.elapsed();
            looks += 1;
            assert!(now.is_some());
            if now != last {
                flips += 1;
                last = now;
            }
            std::thread::sleep(std::time::Duration::from_millis(1));
        }
        println!("{flips} flips in {looks} looks, {:?} each", asking / looks);
    }
}
