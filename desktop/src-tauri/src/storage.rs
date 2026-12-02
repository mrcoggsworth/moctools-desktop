use rusqlite::{params, Connection};
use serde::{Deserialize, Serialize};
use std::path::Path;

pub const THEMES: [&str; 10] = [
    "midnight",
    "ember",
    "terminal",
    "arctic",
    "rose",
    "dracula",
    "abyss",
    "cyberpunk",
    "forest",
    "sand",
];

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Preferences {
    pub theme: String,
    pub favorites: Vec<String>,
    pub record_activity: bool,
}

impl Default for Preferences {
    fn default() -> Self {
        Self {
            theme: "midnight".into(),
            favorites: vec![],
            record_activity: true,
        }
    }
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Activity {
    id: i64,
    tool_id: String,
    created_at: String,
    duration_ms: i64,
}

pub struct Database {
    connection: Connection,
}

impl Database {
    pub fn open(path: impl AsRef<Path>) -> Result<Self, String> {
        let connection =
            Connection::open(path).map_err(|e| format!("Could not open local preferences: {e}"))?;
        connection.execute_batch(
            "PRAGMA journal_mode=WAL;
             CREATE TABLE IF NOT EXISTS preferences (id INTEGER PRIMARY KEY CHECK (id = 1), value TEXT NOT NULL);
             CREATE TABLE IF NOT EXISTS activity (id INTEGER PRIMARY KEY, tool_id TEXT NOT NULL, created_at TEXT NOT NULL, duration_ms INTEGER NOT NULL);
             PRAGMA user_version=1;"
        ).map_err(|e| format!("Could not initialize local preferences: {e}"))?;
        Ok(Self { connection })
    }

    pub fn preferences(&self) -> Result<Preferences, String> {
        let mut statement = self
            .connection
            .prepare("SELECT value FROM preferences WHERE id=1")
            .map_err(|e| e.to_string())?;
        let mut rows = statement.query([]).map_err(|e| e.to_string())?;
        match rows.next().map_err(|e| e.to_string())? {
            Some(row) => {
                let json: String = row.get(0).map_err(|e| e.to_string())?;
                serde_json::from_str(&json)
                    .map_err(|_| "Local preferences could not be read.".into())
            }
            None => Ok(Preferences::default()),
        }
    }

    pub fn save_preferences(&self, mut preferences: Preferences) -> Result<Preferences, String> {
        if !THEMES.contains(&preferences.theme.as_str()) {
            return Err("Choose an available theme.".into());
        }
        preferences
            .favorites
            .retain(|id| crate::tools::TOOL_IDS.contains(&id.as_str()));
        preferences.favorites.sort();
        preferences.favorites.dedup();
        let value = serde_json::to_string(&preferences).map_err(|e| e.to_string())?;
        self.connection.execute("INSERT INTO preferences(id, value) VALUES(1, ?1) ON CONFLICT(id) DO UPDATE SET value=excluded.value", [value]).map_err(|e| e.to_string())?;
        Ok(preferences)
    }

    pub fn record(&self, tool_id: &str, duration_ms: i64) -> Result<(), String> {
        if !self.preferences()?.record_activity {
            return Ok(());
        }
        self.connection
            .execute(
                "INSERT INTO activity(tool_id, created_at, duration_ms) VALUES(?1, ?2, ?3)",
                params![tool_id, chrono::Utc::now().to_rfc3339(), duration_ms],
            )
            .map_err(|e| e.to_string())?;
        self.connection.execute("DELETE FROM activity WHERE id NOT IN (SELECT id FROM activity ORDER BY id DESC LIMIT 200)", []).map_err(|e| e.to_string())?;
        Ok(())
    }

    pub fn activity(&self) -> Result<Vec<Activity>, String> {
        let mut statement = self.connection.prepare("SELECT id, tool_id, created_at, duration_ms FROM activity ORDER BY id DESC LIMIT 200").map_err(|e| e.to_string())?;
        let rows = statement
            .query_map([], |row| {
                Ok(Activity {
                    id: row.get(0)?,
                    tool_id: row.get(1)?,
                    created_at: row.get(2)?,
                    duration_ms: row.get(3)?,
                })
            })
            .map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>()
            .map_err(|e| e.to_string())
    }

    pub fn clear_activity(&self) -> Result<(), String> {
        self.connection
            .execute("DELETE FROM activity", [])
            .map_err(|e| e.to_string())?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn preferences_and_metadata_survive_restart() {
        let directory = tempfile::tempdir().unwrap();
        let path = directory.path().join("preferences.sqlite3");
        {
            let db = Database::open(&path).unwrap();
            let saved = db
                .save_preferences(Preferences {
                    theme: "ember".into(),
                    favorites: vec!["base64".into(), "fake".into(), "base64".into()],
                    record_activity: true,
                })
                .unwrap();
            assert_eq!(saved.favorites, vec!["base64"]);
            db.record("base64", 2).unwrap();
        }
        let reopened = Database::open(&path).unwrap();
        assert_eq!(reopened.preferences().unwrap().theme, "ember");
        let entries = serde_json::to_value(reopened.activity().unwrap()).unwrap();
        assert_eq!(entries[0]["toolId"], "base64");
        let keys = entries[0]
            .as_object()
            .unwrap()
            .keys()
            .cloned()
            .collect::<Vec<_>>();
        assert_eq!(keys, ["createdAt", "durationMs", "id", "toolId"]);
        reopened.clear_activity().unwrap();
        assert!(reopened.activity().unwrap().is_empty());
    }

    #[test]
    fn activity_can_be_disabled_and_is_bounded() {
        let db = Database::open(":memory:").unwrap();
        for _ in 0..205 {
            db.record("jwt-decoder", 1).unwrap();
        }
        assert_eq!(db.activity().unwrap().len(), 200);
        let mut preferences = db.preferences().unwrap();
        preferences.record_activity = false;
        db.save_preferences(preferences).unwrap();
        db.clear_activity().unwrap();
        db.record("password-generator", 1).unwrap();
        assert!(db.activity().unwrap().is_empty());
    }
}
