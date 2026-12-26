use std::{
    collections::HashMap,
    iter::FromIterator,
    sync::{Arc, Mutex},
};

use sciter::Value;

use hbb_common::{
    allow_err,
    config::{LocalConfig, PeerConfig},
    log,
};

#[cfg(not(feature = "flutter"))]
use crate::ui_session_interface::Session;
use crate::{common::get_app_name, ipc, ui_interface::*};

mod cm;
#[cfg(feature = "inline")]
pub mod inline;
pub mod remote;

#[allow(dead_code)]
type Status = (i32, bool, i64, String);

lazy_static::lazy_static! {
    // stupid workaround for https://sciter.com/forums/topic/crash-on-latest-tis-mac-sdk-sometimes/
    static ref STUPID_VALUES: Mutex<Vec<Arc<Vec<Value>>>> = Default::default();
}

#[cfg(not(feature = "flutter"))]
lazy_static::lazy_static! {
    pub static ref CUR_SESSION: Arc<Mutex<Option<Session<remote::SciterHandler>>>> = Default::default();
}

struct UIHostHandler;

pub fn start(args: &mut [String]) {
    #[cfg(target_os = "macos")]
    crate::platform::delegate::show_dock();
    #[cfg(all(target_os = "linux", feature = "inline"))]
    {
        let app_dir = std::env::var("APPDIR").unwrap_or("".to_string());
        let mut so_path = "/usr/share/rustdesk/libsciter-gtk.so".to_owned();
        for (prefix, dir) in [
            ("", "/usr"),
            ("", "/app"),
            (&app_dir, "/usr"),
            (&app_dir, "/app"),
        ]
        .iter()
        {
            let path = format!("{prefix}{dir}/share/rustdesk/libsciter-gtk.so");
            if std::path::Path::new(&path).exists() {
                so_path = path;
                break;
            }
        }
        sciter::set_library(&so_path).ok();
    }
    #[cfg(windows)]
    // Check if there is a sciter.dll nearby.
    if let Ok(exe) = std::env::current_exe() {
        if let Some(parent) = exe.parent() {
            let sciter_dll_path = parent.join("sciter.dll");
            if sciter_dll_path.exists() {
                // Try to set the sciter dll.
                let p = sciter_dll_path.to_string_lossy().to_string();
                log::debug!("Found dll:{}, \n {:?}", p, sciter::set_library(&p));
            }
        }
    }
    // https://github.com/c-smile/sciter-sdk/blob/master/include/sciter-x-types.h
    // https://github.com/rustdesk/rustdesk/issues/132#issuecomment-886069737
    #[cfg(windows)]
    allow_err!(sciter::set_options(sciter::RuntimeOptions::GfxLayer(
        sciter::GFX_LAYER::WARP
    )));
    use sciter::SCRIPT_RUNTIME_FEATURES::*;
    allow_err!(sciter::set_options(sciter::RuntimeOptions::ScriptFeatures(
        ALLOW_FILE_IO as u8 | ALLOW_SOCKET_IO as u8 | ALLOW_EVAL as u8 | ALLOW_SYSINFO as u8
    )));
    let mut frame = sciter::WindowBuilder::main_window().create();
    #[cfg(windows)]
    allow_err!(sciter::set_options(sciter::RuntimeOptions::UxTheming(true)));
    frame.set_title(&crate::get_app_name());
    #[cfg(target_os = "macos")]
    crate::platform::delegate::make_menubar(frame.get_host(), args.is_empty());
    #[cfg(windows)]
    crate::platform::try_set_window_foreground(frame.get_hwnd() as _);
    let page;
    if args.len() > 1 && args[0] == "--play" {
        args[0] = "--connect".to_owned();
        let path: std::path::PathBuf = (&args[1]).into();
        let id = path
            .file_stem()
            .map(|p| p.to_str().unwrap_or(""))
            .unwrap_or("")
            .to_owned();
        args[1] = id;
    }
    if args.is_empty() {
        std::thread::spawn(move || check_zombie());
        crate::common::check_software_update();
        frame.event_handler(UI {});
        frame.sciter_handler(UIHostHandler {});
        page = "index.html";
        // Start pulse audio local server.
        #[cfg(target_os = "linux")]
        std::thread::spawn(crate::ipc::start_pa);
    } else if args[0] == "--install" {
        frame.event_handler(UI {});
        frame.sciter_handler(UIHostHandler {});
        page = "install.html";
    } else if args[0] == "--cm" {
        frame.register_behavior("connection-manager", move || {
            Box::new(cm::SciterConnectionManager::new())
        });
        page = "cm.html";
        *cm::HIDE_CM.lock().unwrap() = crate::ipc::get_config("hide_cm")
            .ok()
            .flatten()
            .unwrap_or_default()
            == "true";
    } else if (args[0] == "--connect"
        || args[0] == "--file-transfer"
        || args[0] == "--port-forward"
        || args[0] == "--rdp")
        && args.len() > 1
    {
        #[cfg(windows)]
        {
            let hw = frame.get_host().get_hwnd();
            crate::platform::windows::enable_lowlevel_keyboard(hw as _);
        }
        let mut iter = args.iter();
        let Some(cmd) = iter.next() else {
            log::error!("Failed to get cmd arg");
            return;
        };
        let cmd = cmd.to_owned();
        let Some(id) = iter.next() else {
            log::error!("Failed to get id arg");
            return;
        };
        let id = id.to_owned();
        let pass = iter.next().unwrap_or(&"".to_owned()).clone();
        let args: Vec<String> = iter.map(|x| x.clone()).collect();
        frame.set_title(&id);
        frame.register_behavior("native-remote", move || {
            let handler =
                remote::SciterSession::new(cmd.clone(), id.clone(), pass.clone(), args.clone());
            #[cfg(not(feature = "flutter"))]
            {
                *CUR_SESSION.lock().unwrap() = Some(handler.inner());
            }
            Box::new(handler)
        });
        page = "remote.html";
    } else {
        log::error!("Wrong command: {:?}", args);
        return;
    }
    #[cfg(feature = "inline")]
    {
        let html = if page == "index.html" {
            inline::get_index()
        } else if page == "cm.html" {
            inline::get_cm()
        } else if page == "install.html" {
            inline::get_install()
        } else {
            inline::get_remote()
        };
        frame.load_html(html.as_bytes(), Some(page));
    }
    #[cfg(not(feature = "inline"))]
    frame.load_file(&format!(
        "file://{}/src/ui/{}",
        std::env::current_dir()
            .map(|c| c.display().to_string())
            .unwrap_or("".to_owned()),
        page
    ));
    let hide_cm = *cm::HIDE_CM.lock().unwrap();
    if !args.is_empty() && args[0] == "--cm" && hide_cm {
        // run_app calls expand(show) + run_loop, we use collapse(hide) + run_loop instead to create a hidden window
        frame.collapse(true);
        frame.run_loop();
        return;
    }
    frame.run_app();
}

struct UI {}

impl UI {
    fn recent_sessions_updated(&self) -> bool {
        recent_sessions_updated()
    }

    fn get_id(&self) -> String {
        ipc::get_id()
    }

    fn temporary_password(&mut self) -> String {
        temporary_password()
    }

    fn update_temporary_password(&self) {
        update_temporary_password()
    }

    fn set_permanent_password(&self, password: String) {
        let _ = set_permanent_password_with_result(password);
    }

    fn is_local_permanent_password_set(&self) -> bool {
        is_local_permanent_password_set()
    }

    fn is_permanent_password_set(&self) -> bool {
        is_permanent_password_set()
    }

    fn get_remote_id(&mut self) -> String {
        LocalConfig::get_remote_id()
    }

    fn set_remote_id(&mut self, id: String) {
        LocalConfig::set_remote_id(&id);
    }

    fn goto_install(&mut self) {
        goto_install();
    }

    fn install_me(&mut self, _options: String, _path: String) {
        install_me(_options, _path, false, false);
    }

    fn update_me(&self, _path: String) {
        update_me(_path);
    }

    fn run_without_install(&self) {
        run_without_install();
    }

    fn show_run_without_install(&self) -> bool {
        show_run_without_install()
    }

    fn get_license(&self) -> String {
        get_license()
    }

    fn get_option(&self, key: String) -> String {
        get_option(key)
    }

    fn get_local_option(&self, key: String) -> String {
        get_local_option(key)
    }

    fn set_local_option(&self, key: String, value: String) {
        set_local_option(key, value);
    }

    fn peer_has_password(&self, id: String) -> bool {
        peer_has_password(id)
    }

    fn forget_password(&self, id: String) {
        forget_password(id)
    }

    fn get_peer_option(&self, id: String, name: String) -> String {
        get_peer_option(id, name)
    }

    fn set_peer_option(&self, id: String, name: String, value: String) {
        set_peer_option(id, name, value)
    }

    fn using_public_server(&self) -> bool {
        crate::using_public_server()
    }

    fn is_incoming_only(&self) -> bool {
        hbb_common::config::is_incoming_only()
    }

    pub fn is_outgoing_only(&self) -> bool {
        hbb_common::config::is_outgoing_only()
    }

    pub fn is_custom_client(&self) -> bool {
        crate::common::is_custom_client()
    }

    pub fn is_disable_settings(&self) -> bool {
        hbb_common::config::is_disable_settings()
    }

    pub fn is_disable_account(&self) -> bool {
        hbb_common::config::is_disable_account()
    }

    pub fn is_disable_installation(&self) -> bool {
        hbb_common::config::is_disable_installation()
    }

    pub fn is_disable_ab(&self) -> bool {
        hbb_common::config::is_disable_ab()
    }

    fn get_options(&self) -> Value {
        let hashmap: HashMap<String, String> =
            serde_json::from_str(&get_options()).unwrap_or_default();
        let mut m = Value::map();
        for (k, v) in hashmap {
            m.set_item(k, v);
        }
        m
    }

    fn test_if_valid_server(&self, host: String, test_with_proxy: bool) -> String {
        test_if_valid_server(host, test_with_proxy)
    }

    fn get_sound_inputs(&self) -> Value {
        Value::from_iter(get_sound_inputs())
    }

    fn set_options(&self, v: Value) {
        let mut m = HashMap::new();
        for (k, v) in v.items() {
            if let Some(k) = k.as_string() {
                if let Some(v) = v.as_string() {
                    if !v.is_empty() {
                        m.insert(k, v);
                    }
                }
            }
        }
        set_options(m);
    }

    fn set_option(&self, key: String, value: String) {
        set_option(key, value);
    }

    fn install_path(&mut self) -> String {
        install_path()
    }

    fn install_options(&self) -> String {
        install_options()
    }

    fn get_socks(&self) -> Value {
        Value::from_iter(get_socks())
    }

    fn set_socks(&self, proxy: String, username: String, password: String) {
        set_socks(proxy, username, password)
    }

    fn is_installed(&self) -> bool {
        is_installed()
    }

    fn get_supported_privacy_mode_impls(&self) -> String {
        serde_json::to_string(&crate::privacy_mode::get_supported_privacy_mode_impl())
            .unwrap_or_default()
    }

    fn is_root(&self) -> bool {
        is_root()
    }

    fn is_release(&self) -> bool {
        #[cfg(not(debug_assertions))]
        return true;
        #[cfg(debug_assertions)]
        return false;
    }

    fn is_share_rdp(&self) -> bool {
        is_share_rdp()
    }

    fn set_share_rdp(&self, _enable: bool) {
        set_share_rdp(_enable);
    }

    fn is_installed_lower_version(&self) -> bool {
        is_installed_lower_version()
    }

    fn closing(&mut self, x: i32, y: i32, w: i32, h: i32) {
        crate::server::input_service::fix_key_down_timeout_at_exit();
        LocalConfig::set_size(x, y, w, h);
    }

    fn get_size(&mut self) -> Value {
        let s = LocalConfig::get_size();
        let mut v = Vec::new();
        v.push(s.0);
        v.push(s.1);
        v.push(s.2);
        v.push(s.3);
        Value::from_iter(v)
    }

    fn get_mouse_time(&self) -> f64 {
        get_mouse_time()
    }

    fn check_mouse_time(&self) {
        check_mouse_time()
    }

    fn get_connect_status(&mut self) -> Value {
        let mut v = Value::array(0);
        let x = get_connect_status();
        v.push(x.status_num);
        v.push(x.key_confirmed);
        v.push(x.id);
        v
    }

    #[inline]
    fn get_peer_value(id: String, p: PeerConfig) -> Value {
        let values = vec![
            id,
            p.info.username.clone(),
            p.info.hostname.clone(),
            p.info.platform.clone(),
            p.options.get("alias").unwrap_or(&"".to_owned()).to_owned(),
        ];
        Value::from_iter(values)
    }

    fn get_peer(&self, id: String) -> Value {
        let c = get_peer(id.clone());
        Self::get_peer_value(id, c)
    }

    fn get_fav(&self) -> Value {
        Value::from_iter(get_fav())
    }

    fn store_fav(&self, fav: Value) {
        let mut tmp = vec![];
        fav.values().for_each(|v| {
            if let Some(v) = v.as_string() {
                if !v.is_empty() {
                    tmp.push(v);
                }
            }
        });
        store_fav(tmp);
    }

    fn get_recent_sessions(&mut self) -> Value {
        // to-do: limit number of recent sessions, and remove old peer file
        let peers: Vec<Value> = PeerConfig::peers(None)
            .drain(..)
            .map(|p| Self::get_peer_value(p.0, p.2))
            .collect();
        Value::from_iter(peers)
    }

    fn get_icon(&mut self) -> String {
        get_icon()
    }

    fn remove_peer(&mut self, id: String) {
        PeerConfig::remove(&id);
    }

    fn remove_discovered(&mut self, id: String) {
        remove_discovered(id);
    }

    fn send_wol(&mut self, id: String) {
        crate::lan::send_wol(id)
    }

    fn new_remote(&mut self, id: String, remote_type: String, force_relay: bool) {
        new_remote(id, remote_type, force_relay)
    }

    fn is_process_trusted(&mut self, _prompt: bool) -> bool {
        is_process_trusted(_prompt)
    }

    fn is_can_screen_recording(&mut self, _prompt: bool) -> bool {
        is_can_screen_recording(_prompt)
    }

    fn is_installed_daemon(&mut self, _prompt: bool) -> bool {
        is_installed_daemon(_prompt)
    }

    fn get_error(&mut self) -> String {
        get_error()
    }

    fn is_login_wayland(&mut self) -> bool {
        is_login_wayland()
    }

    fn current_is_wayland(&mut self) -> bool {
        current_is_wayland()
    }

    fn get_software_update_url(&self) -> String {
        crate::SOFTWARE_UPDATE_URL.lock().unwrap().clone()
    }

    fn get_new_version(&self) -> String {
        get_new_version()
    }

    fn get_version(&self) -> String {
        get_version()
    }

    fn get_fingerprint(&self) -> String {
        get_fingerprint()
    }

    fn get_app_name(&self) -> String {
        get_app_name()
    }

    fn get_software_ext(&self) -> String {
        #[cfg(windows)]
        let p = "exe";
        #[cfg(target_os = "macos")]
        let p = "dmg";
        #[cfg(target_os = "linux")]
        let p = "deb";
        p.to_owned()
    }

    fn get_software_store_path(&self) -> String {
        let mut p = std::env::temp_dir();
        let name = crate::SOFTWARE_UPDATE_URL
            .lock()
            .unwrap()
            .split("/")
            .last()
            .map(|x| x.to_owned())
            .unwrap_or(crate::get_app_name());
        p.push(name);
        format!("{}.{}", p.to_string_lossy(), self.get_software_ext())
    }

    fn create_shortcut(&self, _id: String) {
        #[cfg(windows)]
        create_shortcut(_id)
    }

    fn discover(&self) {
        std::thread::spawn(move || {
            allow_err!(crate::lan::discover());
        });
    }

    fn get_lan_peers(&self) -> String {
        // let peers = get_lan_peers()
        //     .into_iter()
        //     .map(|mut peer| {
        //         (
        //             peer.remove("id").unwrap_or_default(),
        //             peer.remove("username").unwrap_or_default(),
        //             peer.remove("hostname").unwrap_or_default(),
        //             peer.remove("platform").unwrap_or_default(),
        //         )
        //     })
        //     .collect::<Vec<(String, String, String, String)>>();
        serde_json::to_string(&get_lan_peers()).unwrap_or_default()
    }

    fn get_uuid(&self) -> String {
        get_uuid()
    }

    fn open_url(&self, url: String) {
        #[cfg(windows)]
        let p = "explorer";
        #[cfg(target_os = "macos")]
        let p = "open";
        #[cfg(target_os = "linux")]
        let p = if std::path::Path::new("/usr/bin/firefox").exists() {
            "firefox"
        } else {
            "xdg-open"
        };
        allow_err!(std::process::Command::new(p).arg(url).spawn());
    }

    fn change_id(&self, id: String) {
        reset_async_job_status();
        let old_id = self.get_id();
        change_id_shared(id, old_id);
    }

    fn http_request(&self, url: String, method: String, body: Option<String>, header: String) {
        http_request(url, method, body, header)
    }

    fn post_request(&self, url: String, body: String, header: String) {
        post_request(url, body, header)
    }

    fn is_ok_change_id(&self) -> bool {
        hbb_common::machine_uid::get().is_ok()
    }

    fn get_async_job_status(&self) -> String {
        get_async_job_status()
    }

    fn get_http_status(&self, url: String) -> Option<String> {
        get_async_http_status(url)
    }

    fn t(&self, name: String) -> String {
        crate::client::translate(name)
    }

    fn is_xfce(&self) -> bool {
        crate::platform::is_xfce()
    }

    fn get_api_server(&self) -> String {
        get_api_server()
    }

    fn has_hwcodec(&self) -> bool {
        has_hwcodec()
    }

    fn has_vram(&self) -> bool {
        has_vram()
    }

    fn get_langs(&self) -> String {
        get_langs()
    }

    fn video_save_directory(&self, root: bool) -> String {
        video_save_directory(root)
    }

    fn handle_relay_id(&self, id: String) -> String {
        handle_relay_id(&id).to_owned()
    }

    fn get_login_device_info(&self) -> String {
        get_login_device_info_json()
    }

    fn support_remove_wallpaper(&self) -> bool {
        support_remove_wallpaper()
    }

    fn has_valid_2fa(&self) -> bool {
        has_valid_2fa()
    }

    fn generate2fa(&self) -> String {
        generate2fa()
    }

    pub fn verify2fa(&self, code: String) -> bool {
        verify2fa(code)
    }

    fn verify_login(&self, raw: String, id: String) -> bool {
        crate::verify_login(&raw, &id)
    }

    fn generate_2fa_img_src(&self, data: String) -> String {
        let v = qrcode_generator::to_png_to_vec(data, qrcode_generator::QrCodeEcc::Low, 128)
            .unwrap_or_default();
        let s = hbb_common::sodiumoxide::base64::encode(
            v,
            hbb_common::sodiumoxide::base64::Variant::Original,
        );
        format!("data:image/png;base64,{s}")
    }

    pub fn check_hwcodec(&self) {
        check_hwcodec()
    }

    fn is_option_fixed(&self, key: String) -> bool {
        crate::ui_interface::is_option_fixed(&key)
    }

    fn get_builtin_option(&self, key: String) -> String {
        crate::ui_interface::get_builtin_option(&key)
    }

    fn is_remote_modify_enabled_by_control_permissions(&self) -> String {
        match crate::ui_interface::is_remote_modify_enabled_by_control_permissions() {
            Some(true) => "true",
            Some(false) => "false",
            None => "",
        }
        .to_string()
    }
}

impl sciter::EventHandler for UI {
    sciter::dispatch_script_call! {
        fn t(String);
        fn get_api_server();
        fn is_xfce();
        fn using_public_server();
        fn is_custom_client();
        fn is_outgoing_only();
        fn is_incoming_only();
        fn is_disable_settings();
        fn is_disable_account();
        fn is_disable_installation();
        fn is_disable_ab();
        fn get_id();
        fn temporary_password();
        fn update_temporary_password();
        fn set_permanent_password(String);
        fn is_local_permanent_password_set();
        fn is_permanent_password_set();
        fn get_remote_id();
        fn set_remote_id(String);
        fn closing(i32, i32, i32, i32);
        fn get_size();
        fn new_remote(String, String, bool);
        fn send_wol(String);
        fn remove_peer(String);
        fn remove_discovered(String);
        fn get_connect_status();
        fn get_mouse_time();
        fn check_mouse_time();
        fn get_recent_sessions();
        fn get_peer(String);
        fn get_fav();
        fn store_fav(Value);
        fn recent_sessions_updated();
        fn get_icon();
        fn install_me(String, String);
        fn is_installed();
        fn get_supported_privacy_mode_impls();
        fn is_root();
        fn is_release();
        fn set_socks(String, String, String);
        fn get_socks();
        fn is_share_rdp();
        fn set_share_rdp(bool);
        fn is_installed_lower_version();
        fn install_path();
        fn install_options();
        fn goto_install();
        fn is_process_trusted(bool);
        fn is_can_screen_recording(bool);
        fn is_installed_daemon(bool);
        fn get_error();
        fn is_login_wayland();
        fn current_is_wayland();
        fn get_options();
        fn get_option(String);
        fn get_local_option(String);
        fn set_local_option(String, String);
        fn get_peer_option(String, String);
        fn peer_has_password(String);
        fn forget_password(String);
        fn set_peer_option(String, String, String);
        fn get_license();
        fn test_if_valid_server(String, bool);
        fn get_sound_inputs();
        fn set_options(Value);
        fn set_option(String, String);
        fn get_software_update_url();
        fn get_new_version();
        fn get_version();
        fn get_fingerprint();
        fn update_me(String);
        fn show_run_without_install();
        fn run_without_install();
        fn get_app_name();
        fn get_software_store_path();
        fn get_software_ext();
        fn open_url(String);
        fn change_id(String);
        fn get_async_job_status();
        fn post_request(String, String, String);
        fn is_ok_change_id();
        fn create_shortcut(String);
        fn discover();
        fn get_lan_peers();
        fn get_uuid();
        fn has_hwcodec();
        fn has_vram();
        fn get_langs();
        fn video_save_directory(bool);
        fn handle_relay_id(String);
        fn get_login_device_info();
        fn support_remove_wallpaper();
        fn has_valid_2fa();
        fn generate2fa();
        fn generate_2fa_img_src(String);
        fn verify2fa(String);
        fn check_hwcodec();
        fn verify_login(String, String);
        fn is_option_fixed(String);
        fn get_builtin_option(String);
        fn is_remote_modify_enabled_by_control_permissions();
    }
}

impl sciter::host::HostHandler for UIHostHandler {
    fn on_graphics_critical_failure(&mut self) {
        log::error!("Critical rendering error: e.g. DirectX gfx driver error. Most probably bad gfx drivers.");
    }
}

#[cfg(not(target_os = "linux"))]
fn get_sound_inputs() -> Vec<String> {
    let mut out = Vec::new();
    use cpal::traits::{DeviceTrait, HostTrait};
    let host = cpal::default_host();
    if let Ok(devices) = host.devices() {
        for device in devices {
            if device.default_input_config().is_err() {
                continue;
            }
            if let Ok(name) = device.name() {
                out.push(name);
            }
        }
    }
    out
}

#[cfg(target_os = "linux")]
fn get_sound_inputs() -> Vec<String> {
    crate::platform::linux::get_pa_sources()
        .drain(..)
        .map(|x| x.1)
        .collect()
}

// sacrifice some memory
pub fn value_crash_workaround(values: &[Value]) -> Arc<Vec<Value>> {
    let persist = Arc::new(values.to_vec());
    STUPID_VALUES.lock().unwrap().push(persist.clone());
    persist
}

pub fn get_icon() -> String {
    // 128x128
    #[cfg(target_os = "macos")]
    // 128x128 on 160x160 canvas, then shrink to 128, mac looks better with padding
    {
        "data:image/png;base64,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".into()
    }
    #[cfg(not(target_os = "macos"))] // 128x128 no padding
    {
        "data:image/png;base64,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".into()
    }
}
