pub fn detect_system_theme() -> &'static str {
    #[cfg(target_os = "windows")]
    {
        use winreg::enums::HKEY_CURRENT_USER;
        use winreg::RegKey;
        let hkcu = RegKey::predef(HKEY_CURRENT_USER);
        if let Ok(key) = hkcu.open_subkey(
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) {
            if let Ok(val) = key.get_value::<u32, _>("AppsUseLightTheme") {
                return if val == 0 { "dark" } else { "light" };
            }
        }
    }
    "light"
}

pub fn resolve_theme(pref: &str) -> &'static str {
    match pref {
        "dark" => "dark",
        "light" => "light",
        _ => detect_system_theme(),
    }
}
