#![allow(non_camel_case_types)]
#![allow(non_snake_case)]
#![allow(non_upper_case_globals)]
#![allow(improper_ctypes)]
#![allow(dead_code)]

include!(concat!(env!("OUT_DIR"), "/yuv_ffi.rs"));

#[cfg(not(target_os = "ios"))]
use crate::PixelBuffer;
use crate::{generate_call_macro, EncodeYuvFormat, TraitPixelBuffer};
use hbb_common::{bail, log, ResultType};

generate_call_macro!(call_yuv, false);

#[cfg(not(target_os = "ios"))]
pub fn convert_to_yuv(
    captured: &PixelBuffer,
    dst_fmt: EncodeYuvFormat,
    dst: &mut Vec<u8>,
    mid_data: &mut Vec<u8>,
) -> ResultType<()> {
    let src = captured.data();
    let src_stride = captured.stride();
    let src_pixfmt = captured.pixfmt();
    let src_width = captured.width();
    let src_height = captured.height();
    if src_width > dst_fmt.w || src_height > dst_fmt.h {
        bail!(
            "src rect > dst rect: ({src_width}, {src_height}) > ({},{})",
            dst_fmt.w,
            dst_fmt.h
        );
    }
    if src_pixfmt == crate::Pixfmt::BGRA
        || src_pixfmt == crate::Pixfmt::RGBA
        || src_pixfmt == crate::Pixfmt::RGB565LE
    {
        // stride is calculated, not real, so we need to check it
        if src_stride[0] < src_width * src_pixfmt.bytes_per_pixel() {
            bail!(
                "src_stride too small: {} < {}",
                src_stride[0],
                src_width * src_pixfmt.bytes_per_pixel()
            );
        }
        if src.len() < src_stride[0] * src_height {
            bail!(
                "wrong src len, {} < {} * {}",
                src.len(),
                src_stride[0],
                src_height
            );
        }
    }
    let align = |x: usize| (x + 63) / 64 * 64;
    let unsupported = format!(
        "unsupported pixfmt conversion: {src_pixfmt:?} -> {:?}",
        dst_fmt.pixfmt
    );

    match (src_pixfmt, dst_fmt.pixfmt) {
        (crate::Pixfmt::BGRA, crate::Pixfmt::I420)
        | (crate::Pixfmt::RGBA, crate::Pixfmt::I420)
        | (crate::Pixfmt::RGB565LE, crate::Pixfmt::I420) => {
            let dst_stride_y = dst_fmt.stride[0];
            let dst_stride_uv = dst_fmt.stride[1];
            dst.resize(dst_fmt.h * dst_stride_y * 2, 0); // waste some memory to ensure memory safety
            let dst_y = dst.as_mut_ptr();
            let dst_u = dst[dst_fmt.u..].as_mut_ptr();
            let dst_v = dst[dst_fmt.v..].as_mut_ptr();
            let f = match src_pixfmt {
                crate::Pixfmt::BGRA => ARGBToI420,
                crate::Pixfmt::RGBA => ABGRToI420,
                crate::Pixfmt::RGB565LE => RGB565ToI420,
                _ => bail!(unsupported),
            };
            call_yuv!(f(
                src.as_ptr(),
                src_stride[0] as _,
                dst_y,
                dst_stride_y as _,
                dst_u,
                dst_stride_uv as _,
                dst_v,
                dst_stride_uv as _,
                src_width as _,
                src_height as _,
            ));
        }
        (crate::Pixfmt::BGRA, crate::Pixfmt::NV12)
        | (crate::Pixfmt::RGBA, crate::Pixfmt::NV12)
        | (crate::Pixfmt::RGB565LE, crate::Pixfmt::NV12) => {
            let dst_stride_y = dst_fmt.stride[0];
            let dst_stride_uv = dst_fmt.stride[1];
            dst.resize(
                align(dst_fmt.h) * (align(dst_stride_y) + align(dst_stride_uv / 2)),
                0,
            );
            let dst_y = dst.as_mut_ptr();
            let dst_uv = dst[dst_fmt.u..].as_mut_ptr();
            let (input, input_stride) = match src_pixfmt {
                crate::Pixfmt::BGRA => (src.as_ptr(), src_stride[0]),
                crate::Pixfmt::RGBA => (src.as_ptr(), src_stride[0]),
                crate::Pixfmt::RGB565LE => {
                    let mid_stride = src_width * 4;
                    mid_data.resize(mid_stride * src_height, 0);
                    call_yuv!(RGB565ToARGB(
                        src.as_ptr(),
                        src_stride[0] as _,
                        mid_data.as_mut_ptr(),
                        mid_stride as _,
                        src_width as _,
                        src_height as _,
                    ));
                    (mid_data.as_ptr(), mid_stride)
                }
                _ => bail!(unsupported),
            };
            let f = match src_pixfmt {
                crate::Pixfmt::BGRA => ARGBToNV12,
                crate::Pixfmt::RGBA => ABGRToNV12,
                crate::Pixfmt::RGB565LE => ARGBToNV12,
                _ => bail!(unsupported),
            };
            call_yuv!(f(
                input,
                input_stride as _,
                dst_y,
                dst_stride_y as _,
                dst_uv,
                dst_stride_uv as _,
                src_width as _,
                src_height as _,
            ));
        }
        (crate::Pixfmt::BGRA, crate::Pixfmt::I444)
        | (crate::Pixfmt::RGBA, crate::Pixfmt::I444)
        | (crate::Pixfmt::RGB565LE, crate::Pixfmt::I444) => {
            let dst_stride_y = dst_fmt.stride[0];
            let dst_stride_u = dst_fmt.stride[1];
            let dst_stride_v = dst_fmt.stride[2];
            dst.resize(
                align(dst_fmt.h)
                    * (align(dst_stride_y) + align(dst_stride_u) + align(dst_stride_v)),
                0,
            );
            let dst_y = dst.as_mut_ptr();
            let dst_u = dst[dst_fmt.u..].as_mut_ptr();
            let dst_v = dst[dst_fmt.v..].as_mut_ptr();
            let (input, input_stride) = match src_pixfmt {
                crate::Pixfmt::BGRA => (src.as_ptr(), src_stride[0]),
                crate::Pixfmt::RGBA => {
                    mid_data.resize(src.len(), 0);
                    call_yuv!(ABGRToARGB(
                        src.as_ptr(),
                        src_stride[0] as _,
                        mid_data.as_mut_ptr(),
                        src_stride[0] as _,
                        src_width as _,
                        src_height as _,
                    ));
                    (mid_data.as_ptr(), src_stride[0])
                }
                crate::Pixfmt::RGB565LE => {
                    let mid_stride = src_width * 4;
                    mid_data.resize(mid_stride * src_height, 0);
                    call_yuv!(RGB565ToARGB(
                        src.as_ptr(),
                        src_stride[0] as _,
                        mid_data.as_mut_ptr(),
                        mid_stride as _,
                        src_width as _,
                        src_height as _,
                    ));
                    (mid_data.as_ptr(), mid_stride)
                }
                _ => bail!(unsupported),
            };

            call_yuv!(ARGBToI444(
                input,
                input_stride as _,
                dst_y,
                dst_stride_y as _,
                dst_u,
                dst_stride_u as _,
                dst_v,
                dst_stride_v as _,
                src_width as _,
                src_height as _,
            ));
        }
        (crate::Pixfmt::I420, crate::Pixfmt::I420) => {
            // Planes without gaps (`TraitCapturer::set_yuv420`); `src_stride` is none of theirs.
            let y_len = src_width * src_height;
            let (uv_width, uv_height) = ((src_width + 1) / 2, (src_height + 1) / 2);
            let uv_len = uv_width * uv_height;
            if src.len() < y_len + 2 * uv_len {
                bail!("wrong src len, {} < {}", src.len(), y_len + 2 * uv_len);
            }
            let (dst_stride_y, dst_stride_uv) = (dst_fmt.stride[0], dst_fmt.stride[1]);
            dst.resize(dst_fmt.h * dst_stride_y * 2, 0); // as for RGB
            for (from, width, height, to, stride) in [
                (0, src_width, src_height, 0, dst_stride_y),
                (y_len, uv_width, uv_height, dst_fmt.u, dst_stride_uv),
                (y_len + uv_len, uv_width, uv_height, dst_fmt.v, dst_stride_uv),
            ] {
                for row in 0..height {
                    dst[to + row * stride..][..width]
                        .copy_from_slice(&src[from + row * width..][..width]);
                }
            }
        }
        _ => {
            bail!(unsupported);
        }
    }
    Ok(())
}

#[cfg(not(target_os = "ios"))]
pub fn convert(captured: &PixelBuffer, pixfmt: crate::Pixfmt, dst: &mut Vec<u8>) -> ResultType<()> {
    if captured.pixfmt() == pixfmt {
        dst.extend_from_slice(captured.data());
        return Ok(());
    }

    let src = captured.data();
    let src_stride = captured.stride();
    let src_pixfmt = captured.pixfmt();
    let src_width = captured.width();
    let src_height = captured.height();

    let unsupported = format!(
        "unsupported pixfmt conversion: {src_pixfmt:?} -> {:?}",
        pixfmt
    );

    match (src_pixfmt, pixfmt) {
        (crate::Pixfmt::BGRA, crate::Pixfmt::RGBA) | (crate::Pixfmt::RGBA, crate::Pixfmt::BGRA) => {
            dst.resize(src.len(), 0);
            call_yuv!(ABGRToARGB(
                src.as_ptr(),
                src_stride[0] as _,
                dst.as_mut_ptr(),
                src_stride[0] as _,
                src_width as _,
                src_height as _,
            ));
        }
        _ => {
            bail!(unsupported);
        }
    }
    Ok(())
}

#[cfg(all(test, target_os = "linux"))]
mod tests {
    use super::*;
    use crate::Pixfmt;

    fn layout(w: usize, h: usize, stride_y: usize, stride_uv: usize) -> EncodeYuvFormat {
        EncodeYuvFormat {
            pixfmt: Pixfmt::I420,
            w,
            h,
            stride: vec![stride_y, stride_uv, stride_uv],
            u: stride_y * h,
            v: stride_y * h + stride_uv * ((h + 1) / 2),
        }
    }

    /// Every byte of the picture, plane by plane, out of a buffer with these strides.
    fn planes(yuv: &[u8], fmt: &EncodeYuvFormat, w: usize, h: usize) -> Vec<u8> {
        let (cw, ch) = ((w + 1) / 2, (h + 1) / 2);
        let mut out = Vec::new();
        for (at, stride, w, h) in
            [(0, fmt.stride[0], w, h), (fmt.u, fmt.stride[1], cw, ch), (fmt.v, fmt.stride[1], cw, ch)]
        {
            (0..h).for_each(|y| out.extend_from_slice(&yuv[at + y * stride..][..w]));
        }
        out
    }

    #[test]
    fn a_drm_i420_frame_reaches_the_encoder_unchanged_whatever_its_strides() {
        for (w, h) in [(64, 4), (6, 4), (5, 3)] {
            let len = w * h + 2 * ((w + 1) / 2) * ((h + 1) / 2);
            let src: Vec<u8> = (0..len).map(|i| (i * 7 + 1) as u8).collect();
            for (sy, suv) in [(w, (w + 1) / 2), (w + 10, w)] {
                let fmt = layout(w, h, sy, suv);
                let (mut dst, mut mid) = (Vec::new(), Vec::new());
                let frame = PixelBuffer::new(&src, Pixfmt::I420, w, h);
                convert_to_yuv(&frame, fmt.clone(), &mut dst, &mut mid).unwrap();
                assert_eq!(planes(&dst, &fmt, w, h), src, "{w}x{h} strides {sy} {suv}");
            }
        }
    }

    #[test]
    fn a_drm_i420_frame_that_is_short_or_too_large_is_refused() {
        let src = vec![0u8; 64 * 4 * 3 / 2];
        let (mut dst, mut mid) = (Vec::new(), Vec::new());
        let short = PixelBuffer::new(&src[..src.len() - 1], Pixfmt::I420, 64, 4);
        assert!(convert_to_yuv(&short, layout(64, 4, 64, 32), &mut dst, &mut mid).is_err());
        let large = PixelBuffer::new(&src, Pixfmt::I420, 64, 4);
        assert!(convert_to_yuv(&large, layout(32, 4, 32, 16), &mut dst, &mut mid).is_err());
    }
}
