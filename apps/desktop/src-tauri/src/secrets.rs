// Secrets such as ANTHROPIC_API_KEY, kept in the operating system's keychain (Keychain on macOS, Credential Manager on
// Windows, Secret Service on Linux). Nothing here writes a secret to a file.

use keyring::Entry;

const SERVICE: &str = "GithubMaster";

/// True when a secret name is short and plain: letters, digits, dots, dashes and underscores, at most 100 characters.
fn valid_secret_name(name: &str) -> bool {
    !name.is_empty()
        && name.len() <= 100
        && name
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '-' || c == '.')
}

/// The keychain entry for a secret name, or an error that never repeats the name or a value.
fn secret_entry(name: &str) -> Result<Entry, String> {
    if !valid_secret_name(name) {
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn plain_names_are_valid() {
        for name in ["ANTHROPIC_API_KEY", "gh.token", "my-key_2", &"a".repeat(100)] {
            assert!(valid_secret_name(name), "{name} should be valid");
        }
    }

    #[test]
    fn odd_names_are_refused() {
        // Empty, too long, spaces, path parts, shell and non-ASCII characters never reach the keychain.
        let long = "a".repeat(101);
        for name in ["", long.as_str(), "has space", "../etc", "a/b", "a\\b", "key;rm", "k\u{e9}y", "a\nb"] {
            assert!(!valid_secret_name(name), "{name:?} should be refused");
            assert!(secret_entry(name).is_err());
        }
    }

    #[test]
    fn a_refused_set_never_echoes_the_value() {
        let value = "sk-ant-SECRET-VALUE-123";
        let err = secret_set("bad name".to_string(), value.to_string()).unwrap_err();
        assert!(!err.contains(value), "error leaked the secret: {err}");
        assert!(!err.contains("SECRET"));
    }

    #[test]
    fn an_empty_value_is_refused_before_the_keychain() {
        let err = secret_set("ANTHROPIC_API_KEY".to_string(), String::new()).unwrap_err();
        assert!(err.contains("empty"));
    }

    #[test]
    fn get_and_delete_refuse_bad_names_without_the_keychain() {
        assert!(secret_get("no/slashes".to_string()).is_err());
        assert!(secret_delete("no spaces".to_string()).is_err());
    }
}
