// Native-only entry point for the Rust component generated from src/front.
use auto_ui_runtime::ui::{
    desktop_protocol::native_theme_carrier::NativeThemeCarrier, style::theme,
};

fn native_storage(check: bool) -> Option<std::path::PathBuf> {
    if check {
        let file =
            std::env::temp_dir().join(format!("auto-calc-check-{}.json", std::process::id()));
        std::env::set_var("AUTO_VM_STORAGE_FILE", &file);
        return Some(file);
    }
    if std::env::var_os("AUTO_VM_STORAGE_FILE").is_none() {
        let root = std::env::var_os("LOCALAPPDATA")
            .or_else(|| std::env::var_os("XDG_STATE_HOME"))
            .map(std::path::PathBuf::from)
            .or_else(|| {
                std::env::var_os("HOME").map(|s| std::path::PathBuf::from(s).join(".local/state"))
            });
        if let Some(root) = root {
            let dir = root.join("auto-calc");
            if std::fs::create_dir_all(&dir).is_ok() {
                std::env::set_var("AUTO_VM_STORAGE_FILE", dir.join("state.json"));
            }
        }
    }
    None
}

fn check_native() -> Result<(), String> {
    let mut app = App::new();
    for key in ["2", "+", "3", "Enter"] {
        let msg = app
            .key_message(key)
            .ok_or_else(|| format!("missing key {key}"))?;
        app.on(msg);
    }
    if app.display != "5" || !format!("{:?}", app.view()).contains("SetMode") {
        return Err(format!("native keypad failed: {}", app.display));
    }
    for (expr, expected) in [("0.1+0.2", "OK:0.3"), ("sqrt(81)", "OK:9")] {
        let got = eval_expr_full(expr.into(), "DEG".into(), "0".into(), "NORM".into());
        if got != expected {
            return Err(format!("{expr}: {got}"));
        }
    }
    let bits = p64_eval_expr("0xFF & 0b1111".into(), "DEC".into(), 64, false);
    if !p64_eval_is_ok(bits.clone())
        || p64_fmt(p64_eval_val(bits.clone()), "DEC".into(), 64, false, false) != "15"
    {
        return Err(format!("programmer mode: {bits}"));
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let arg = std::env::args_os().nth(1);
    if arg.as_deref() == Some(std::ffi::OsStr::new("--version")) {
        println!("auto-calc {}", env!("CARGO_PKG_VERSION"));
        return Ok(());
    }
    let check = arg.as_deref() == Some(std::ffi::OsStr::new("--self-check"));
    let scratch = native_storage(check);
    install_generated_ui_host();
    NativeThemeCarrier::with_package(App::__new_uninit(), &__EMBEDDED_THEME_PKG)?;
    theme::set_theme_tree(theme::lookup_theme_tree("Auto").ok_or("missing embedded Auto theme")?);
    theme::set_dark_mode(App::new().dark_mode);
    if check {
        let result = check_native();
        if let Some(file) = scratch {
            let _ = std::fs::remove_file(file);
        }
        result?;
        println!("auto-calc {} native OK", env!("CARGO_PKG_VERSION"));
        return Ok(());
    }
    if std::env::var_os("AUTO_VM_WINDOW").is_none() {
        std::env::set_var("AUTO_VM_WINDOW", "460x560");
    }
    auto_ui_runtime::ui::iced::run_app_with_title::<App>(Some("AutoCalc · 计算器"))
        .map_err(|err| format!("AutoCalc: {err}").into())
}
