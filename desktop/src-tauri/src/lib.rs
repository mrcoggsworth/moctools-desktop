mod storage;
pub mod tools;

use serde::Serialize;
use serde_json::Value;
use std::{sync::Mutex, time::Instant};
use storage::{Activity, Database, Preferences};
use tauri::{Manager, State};
use tauri_plugin_dialog::DialogExt;

struct AppState(Mutex<Database>);

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct ToolResult {
    output: Value,
    duration_ms: u64,
    warning: Option<String>,
}

#[tauri::command]
async fn run_tool(
    app: tauri::AppHandle,
    tool_id: String,
    input: Value,
) -> Result<ToolResult, String> {
    let id = tool_id.clone();
    let start = Instant::now();
    let output = tauri::async_runtime::spawn_blocking(move || tools::execute(&id, input))
        .await
        .map_err(|_| "Tool execution was interrupted.")??;
    let duration_ms = start.elapsed().as_millis().min(i64::MAX as u128) as u64;
    let state = app.state::<AppState>();
    let warning = match state.0.lock() {
        Ok(db) => db
            .record(&tool_id, duration_ms as i64)
            .err()
            .map(|_| "Result is ready, but activity could not be saved.".into()),
        Err(_) => Some("Result is ready, but activity could not be saved.".into()),
    };
    Ok(ToolResult {
        output,
        duration_ms,
        warning,
    })
}

#[tauri::command]
fn load_preferences(state: State<'_, AppState>) -> Result<Preferences, String> {
    state
        .0
        .lock()
        .map_err(|_| "Local preferences are busy.")?
        .preferences()
}

#[tauri::command]
fn save_preferences(
    state: State<'_, AppState>,
    preferences: Preferences,
) -> Result<Preferences, String> {
    state
        .0
        .lock()
        .map_err(|_| "Local preferences are busy.")?
        .save_preferences(preferences)
}

#[tauri::command]
fn load_activity(state: State<'_, AppState>) -> Result<Vec<Activity>, String> {
    state
        .0
        .lock()
        .map_err(|_| "Local activity is busy.")?
        .activity()
}

#[tauri::command]
fn clear_activity(state: State<'_, AppState>) -> Result<(), String> {
    state
        .0
        .lock()
        .map_err(|_| "Local activity is busy.")?
        .clear_activity()
}

#[tauri::command]
async fn export_result(
    app: tauri::AppHandle,
    text: String,
    format: String,
) -> Result<bool, String> {
    if text.len() > 8 * tools::MAX_INPUT_BYTES {
        return Err("This export is too large.".into());
    }
    let extension = match format.as_str() {
        "json" => "json",
        "txt" => "txt",
        _ => return Err("Unsupported export format.".into()),
    };
    tauri::async_runtime::spawn_blocking(move || {
        let selection = app
            .dialog()
            .file()
            .set_title("Export tool result")
            .set_file_name(format!("mocktools-result.{extension}"))
            .add_filter("Tool result", &[extension])
            .blocking_save_file();
        match selection {
            Some(file) => {
                let path = file.into_path().map_err(|_| "Choose a local file.")?;
                std::fs::write(path, text)
                    .map_err(|e| format!("Could not save the result: {e}"))?;
                Ok(true)
            }
            None => Ok(false),
        }
    })
    .await
    .map_err(|_| "Export was interrupted.")?
}

pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_clipboard_manager::init())
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_window_state::Builder::default().build())
        .setup(|app| {
            let directory = app.path().app_data_dir()?;
            std::fs::create_dir_all(&directory)?;
            let db = Database::open(directory.join("mocktools.sqlite3"))
                .map_err(std::io::Error::other)?;
            app.manage(AppState(Mutex::new(db)));
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            run_tool,
            load_preferences,
            save_preferences,
            load_activity,
            clear_activity,
            export_result
        ])
        .run(tauri::generate_context!())
        .expect("Could not start MockTools Desktop");
}
