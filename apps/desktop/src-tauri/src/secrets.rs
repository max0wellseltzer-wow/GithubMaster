// Secrets such as ANTHROPIC_API_KEY, kept in the operating system's keychain (Keychain on macOS, Credential Manager on
// Windows, Secret Service on Linux). Nothing here writes a secret to a file.

use keyring::Entry;

const SERVICE: &str = "GithubMaster";

/// The keychain entry for a secret name. Names are short and plain: letters, digits, dots, dashes and underscores.
fn secret_entry(name: &str) -> Result<Entry, String> {
    let ok = !name.is_empty()
        && name.len() <= 100
        && name
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '-' || c == '.');
    if !ok {
        return Err("A secret name uses only letters, digits, dots, dashes and underscores.".to_string());
    }
    Entry::new(SERVICE, name).map_err(|e| e.to_string())
}

#[tauri::command]
pub fn secret_set(name: String, value: String) -> Result<(), String> {
    if value.is_empty() {
        return Err("The value is empty. Use Delete to remove a key.".to_string());
    }
    secret_entry(&name)?
        .set_password(&value)
        .map_err(|e| format!("The keychain refused the key: {e}"))
}

/// Returns the stored value, or null when nothing is stored under that name.
#[tauri::command]
pub fn secret_get(name: String) -> Result<Option<String>, String> {
    match secret_entry(&name)?.get_password() {
        Ok(value) => Ok(Some(value)),
        Err(keyring::Error::NoEntry) => Ok(None),
        Err(e) => Err(format!("The keychain could not read the key: {e}")),
    }
}

/// Removes the stored value. Returns false when there was nothing to remove.
#[tauri::command]
pub fn secret_delete(name: String) -> Result<bool, String> {
    match secret_entry(&name)?.delete_credential() {
        Ok(()) => Ok(true),
        Err(keyring::Error::NoEntry) => Ok(false),
        Err(e) => Err(format!("The keychain could not delete the key: {e}")),
    }
}
