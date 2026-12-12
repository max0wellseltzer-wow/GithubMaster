// The tray icon. Its menu lists the tracked workspaces with a mark for each, and its tooltip counts the faults.
// Clicking the icon opens the dashboard window. The icon is green when everything is healthy and red when not.

use tauri::image::Image;
use tauri::menu::{Menu, MenuItem, PredefinedMenuItem};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{App, AppHandle, Manager, Runtime};

use crate::monitor::{MonitorHandle, MonitorMsg, WorkspaceView};

const TRAY_ID: &str = "main";
const ICON_SIZE: u32 = 32;

/// A solid disc in the state colour: green when healthy, red with faults, grey when no workspace is tracked.
fn status_icon(state: Option<bool>) -> Image<'static> {
    let (r, g, b) = match state {
        Some(true) => (22, 163, 74),
        Some(false) => (220, 38, 38),
        None => (120, 120, 120),
    };
    let centre = (ICON_SIZE as f32 - 1.0) / 2.0;
    let radius = 13.0_f32;
    let mut pixels = Vec::with_capacity((ICON_SIZE * ICON_SIZE * 4) as usize);
    for y in 0..ICON_SIZE {
        for x in 0..ICON_SIZE {
            let dx = x as f32 - centre;
            let dy = y as f32 - centre;
            if (dx * dx + dy * dy).sqrt() <= radius {
                pixels.extend_from_slice(&[r, g, b, 255]);
            } else {
                pixels.extend_from_slice(&[0, 0, 0, 0]);
            }
        }
    }
    Image::new_owned(pixels, ICON_SIZE, ICON_SIZE)
}

/// The menu: one row per workspace, then the three actions.
fn build_menu<R: Runtime>(app: &AppHandle<R>, list: &[WorkspaceView]) -> tauri::Result<Menu<R>> {
    let menu = Menu::new(app)?;
    if list.is_empty() {
        menu.append(&MenuItem::with_id(app, "none", "No workspaces tracked yet", false, None::<&str>)?)?;
    }
    for ws in list {
        let mark = if ws.healthy { "[ok]" } else { "[faults]" };
        let label = format!("{mark} {}", ws.name);
        menu.append(&MenuItem::with_id(app, format!("ws:{}", ws.path), label, true, None::<&str>)?)?;
    }
    menu.append(&PredefinedMenuItem::separator(app)?)?;
    menu.append(&MenuItem::with_id(app, "open", "Open dashboard", true, None::<&str>)?)?;
    menu.append(&MenuItem::with_id(app, "doctor_all", "Run doctor on all", true, None::<&str>)?)?;
    menu.append(&PredefinedMenuItem::separator(app)?)?;
    menu.append(&MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?)?;
    Ok(menu)
}

/// Creates the tray icon at start. Called once from the app setup.
pub fn build_tray(app: &App) -> tauri::Result<()> {
    let handle = app.handle();
    let menu = build_menu(handle, &[])?;
    TrayIconBuilder::with_id(TRAY_ID)
        .icon(status_icon(None))
        .tooltip("GithubMaster")
        .menu(&menu)
        .show_menu_on_left_click(false)
        .on_menu_event(|app, event| on_menu_pick(app, event.id().as_ref()))
        .on_tray_icon_event(|tray, event| {
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = event
            {
                show_dashboard(tray.app_handle());
            }
        })
        .build(app)?;
    Ok(())
}

/// Redraws the menu, tooltip and icon from the current workspace list.
pub fn refresh_tray<R: Runtime>(app: &AppHandle<R>, list: &[WorkspaceView]) {
    let Some(tray) = app.tray_by_id(TRAY_ID) else {
        return;
    };
    let faults: usize = list.iter().map(WorkspaceView::fault_count).sum();
    let broken = list.iter().filter(|w| !w.healthy).count();
    let tooltip = if list.is_empty() {
        "GithubMaster: no workspaces tracked".to_string()
    } else if faults == 0 {
        format!("GithubMaster: all {} workspace(s) healthy", list.len())
    } else {
        format!("GithubMaster: {faults} fault(s) in {broken} workspace(s)")
    };
    let state = if list.is_empty() { None } else { Some(faults == 0) };
    if let Ok(menu) = build_menu(app, list) {
        let _ = tray.set_menu(Some(menu));
    }
    let _ = tray.set_tooltip(Some(tooltip));
    let _ = tray.set_icon(Some(status_icon(state)));
}

/// Shows the dashboard window, bringing it up from the tray or from the background.
pub fn show_dashboard<R: Runtime>(app: &AppHandle<R>) {
    if let Some(win) = app.get_webview_window("main") {
        let _ = win.unminimize();
        let _ = win.show();
        let _ = win.set_focus();
    }
}

fn on_menu_pick(app: &AppHandle, id: &str) {
    match id {
        "doctor_all" => {
            if let Some(handle) = app.try_state::<MonitorHandle>() {
                handle.send(MonitorMsg::RunDoctorAll);
            }
        }
        "quit" => app.exit(0),
        _ => show_dashboard(app),
    }
}
