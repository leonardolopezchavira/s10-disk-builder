// Desktop shell for the S-10 Disk Builder. It shows app/index.html (the same file as the web version)
// in its own window and saves downloads to the Downloads folder, as Chrome does.
const { app, BrowserWindow, Menu, shell, dialog } = require("electron");
const path = require("path");
const fs = require("fs");

function uniquePath(dir, name) {
  const ext = path.extname(name), base = path.basename(name, ext);
  let p = path.join(dir, name), n = 1;
  while (fs.existsSync(p)) p = path.join(dir, `${base} (${n++})${ext}`);
  return p;
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1400, height: 950, minWidth: 420, minHeight: 500,
    backgroundColor: "#14161b", title: "S-10 Disk Builder",
    webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true, spellcheck: false },
  });
  win.loadFile(path.join(__dirname, "app", "index.html"));

  // Links to web pages open in the default browser, not in the app window.
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:/i.test(url)) shell.openExternal(url);
    return { action: "deny" };
  });
  win.webContents.on("will-navigate", (e, url) => {
    if (!url.startsWith("file:")) { e.preventDefault(); if (/^https?:/i.test(url)) shell.openExternal(url); }
  });

  // Disks, zip files, .syx and WAV files go to Downloads without a dialog.
  win.webContents.session.on("will-download", (_e, item) => {
    const target = uniquePath(app.getPath("downloads"), item.getFilename());
    item.setSavePath(target);
    item.once("done", (_ev, state) => {
      if (state === "completed") { if (app.dock) app.dock.downloadFinished(target); }
      else if (state !== "cancelled") dialog.showErrorBox("Download failed", `${path.basename(target)}: ${state}`);
    });
  });
}

const isMac = process.platform === "darwin";
Menu.setApplicationMenu(Menu.buildFromTemplate([
  ...(isMac ? [{ role: "appMenu" }] : []),
  { role: "fileMenu" },
  { role: "editMenu" },
  { label: "View", submenu: [{ role: "reload" }, { role: "forceReload" }, { type: "separator" },
    { role: "resetZoom" }, { role: "zoomIn" }, { role: "zoomOut" }, { type: "separator" }, { role: "togglefullscreen" },
    { type: "separator" }, { role: "toggleDevTools" }] },
  { role: "windowMenu" },
  { role: "help", submenu: [
    { label: "Show Downloads Folder", click: () => shell.openPath(app.getPath("downloads")) },
    { label: "Project on GitHub", click: () => shell.openExternal("https://github.com/leonardolopezchavira/s10-disk-builder") },
    { label: "Disk format and app notes", click: () => shell.openExternal("https://github.com/leonardolopezchavira/s10-disk-builder/blob/main/docs/disk-builder.md") },
  ] },
]));

app.whenReady().then(() => {
  createWindow();
  app.on("activate", () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
});
app.on("window-all-closed", () => { if (!isMac) app.quit(); });
