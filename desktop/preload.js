// The bridge of the app's own pages (splash.html, setup.html, stopped.html) to main.js (specs/015 contracts/core.md).
// The studio's pages in the main window get nothing from here: they only talk to the studio over HTTP.
"use strict";
const { contextBridge, ipcRenderer } = require("electron");

if (location.protocol === "file:") {
  contextBridge.exposeInMainWorld("setup", {
    check: (draft) => ipcRenderer.invoke("setup:check", draft),
    enableWsl: () => ipcRenderer.invoke("setup:enableWsl"),
    finish: (draft) => ipcRenderer.invoke("setup:finish", draft),
    packaged: () => ipcRenderer.invoke("setup:packaged"),
    pair: (d) => ipcRenderer.invoke("setup:pair", d),
    hostname: () => ipcRenderer.invoke("setup:hostname"),
    installCore: (opts) => ipcRenderer.invoke("setup:installCore", opts),
    chooseCoreDir: () => ipcRenderer.invoke("setup:chooseCoreDir"),
    onProgress: (fn) => ipcRenderer.on("setup:progress", (_e, msg) => fn(msg)),
  });
  contextBridge.exposeInMainWorld("license", {
    state: () => ipcRenderer.invoke("license:state"),
    submit: (key) => ipcRenderer.invoke("license:submit", key),
    onMode: (fn) => ipcRenderer.on("license:mode", (_e, mode) => fn(mode)),
  });
  contextBridge.exposeInMainWorld("share", {
    state: () => ipcRenderer.invoke("share:state"),
    toggle: (on) => ipcRenderer.invoke("share:toggle", on),
    add: () => ipcRenderer.invoke("share:add"),
    remove: (id) => ipcRenderer.invoke("share:remove", id),
    onChange: (fn) => ipcRenderer.on("share:changed", () => fn()),
  });
  contextBridge.exposeInMainWorld("updates", {                     // specs/059: the Updates window
    state: () => ipcRenderer.invoke("updates:state"),
    setToken: (t) => ipcRenderer.invoke("updates:setToken", t),
    removeToken: () => ipcRenderer.invoke("updates:removeToken"),
    check: () => ipcRenderer.invoke("updates:check"),
    openFolder: () => ipcRenderer.invoke("updates:openFolder"),
    onChange: (fn) => ipcRenderer.on("updates:changed", () => fn()),
  });
  contextBridge.exposeInMainWorld("ae", {
    state: () => ipcRenderer.invoke("ae:state"),
    choose: (what) => ipcRenderer.invoke("ae:choose", what),
    reset: () => ipcRenderer.invoke("ae:reset"),
    test: () => ipcRenderer.invoke("ae:test"),
  });
  contextBridge.exposeInMainWorld("client", { retry: () => ipcRenderer.invoke("client:retry"), setup: () => ipcRenderer.invoke("client:setup") });
  contextBridge.exposeInMainWorld("core", {
    restart: () => ipcRenderer.invoke("core:restart"),
    retry: () => ipcRenderer.invoke("core:retry"),
    openLogs: () => ipcRenderer.invoke("core:openLogs"),
    quit: () => ipcRenderer.invoke("core:quit"),
  });
}
