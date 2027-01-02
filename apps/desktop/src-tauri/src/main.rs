#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

#[tauri::command]
fn get_api_base_url() -> String {
    if cfg!(debug_assertions) {
        option_env!("VITE_API_BASE_URL")
            .unwrap_or("http://127.0.0.1:8765")
            .to_string()
    } else {
        // The Windows build script may supply a reviewed HTTPS origin.
        // By default, first-run host setup and client join configure
        // vetmed.local in the Windows hosts file for loopback/LAN routing.
        option_env!("VITE_API_BASE_URL")
            .unwrap_or("https://vetmed.local:8765")
            .to_string()
    }
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![get_api_base_url])
        .run(tauri::generate_context!())
        .expect("error while running Vet med desktop application");
}
