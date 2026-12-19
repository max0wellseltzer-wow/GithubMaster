// Entry point of the GithubMaster desktop app. Calls the library's run() so the same code can also be built as a library.
// On Windows release builds it hides the console window.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    githubmaster_desktop_lib::run()
}
