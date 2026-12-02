fn main() {
    tauri_build::try_build(tauri_build::Attributes::new().app_manifest(
        tauri_build::AppManifest::new().commands(&[
            "run_tool",
            "load_preferences",
            "save_preferences",
            "load_activity",
            "clear_activity",
            "export_result",
        ]),
    ))
    .expect("failed to build Tauri application");
}
