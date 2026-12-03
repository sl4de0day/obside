"use strict";

var ObsideAdblockLazy = {};
ChromeUtils.defineESModuleGetters(ObsideAdblockLazy, {
  AddonManager: "resource://gre/modules/AddonManager.sys.mjs",
  // Obside optimization: resolve the ExtensionPopups module once via a lazy getter
  // instead of ChromeUtils.importESModule() inside showPopup() on every click.
  PanelPopup: "resource:///modules/ExtensionPopups.sys.mjs",
  BasePopup: "resource:///modules/ExtensionPopups.sys.mjs",
});

var ObsideAdblock = {
  EXTENSION_ID: "{d10d0a8e-282e-4cf4-b816-778841a1eb2a}",

  _enabled: false,
  _initialized: false,
  _toggling: false,
  _addonReady: false,

  async init() {
    if (this._initialized) {
      return;
    }
    this._initialized = true;

    this.checkState();

    let toggleAttempts = 0;
    let bindToggle = () => {
      let toggleBtn = document.getElementById("obside-adblock-toggle");
      if (toggleBtn && !toggleBtn._hasObsideListener) {
        toggleBtn._hasObsideListener = true;
        
        toggleBtn.addEventListener("mousedown", (e) => {
          if (e.button !== 0) return;
          e.preventDefault();
          e.stopPropagation();
          ObsideAdblock.showPopup(toggleBtn);
        });

        toggleBtn.addEventListener("contextmenu", (e) => {
          e.preventDefault();
          e.stopPropagation();
          
          let isTrustPanelEnabled = false;
          try {
            isTrustPanelEnabled = Services.prefs.getBoolPref("browser.urlbar.trustPanel.featureGate", false);
          } catch (ex) {}

          if (isTrustPanelEnabled && typeof gTrustPanelHandler !== "undefined") {
            gTrustPanelHandler.showPopup({
              event: e,
              reason: "obsideAdblockButton"
            });
          } else if (typeof gProtectionsHandler !== "undefined") {
            gProtectionsHandler.showProtectionsPopup({
              event: e,
              openingReason: "obsideAdblockButton"
            });
          }
        });
      } else if (!toggleBtn) {
        // Obside fix: bounded retry (~20s) instead of polling getElementById forever.
        if (++toggleAttempts < 40) setTimeout(bindToggle, 500);
      }
    };
    bindToggle();

    Services.prefs.addObserver("privacy.trackingprotection.enabled", this);
    this._initAddonManager();
  },

  showPopup(anchorNode) {
    try {
      const { PanelPopup, BasePopup } = ObsideAdblockLazy;
      let policy = WebExtensionPolicy.getByID(this.EXTENSION_ID);
      if (!policy || !policy.extension) {
        return;
      }
      let extension = policy.extension;
      let existingPopup = BasePopup.for(extension, window);
      if (existingPopup) {
        existingPopup.close();
        return;
      }
      let requested = "";
      try {
        requested = Services.prefs.getCharPref("intl.locale.requested");
      } catch (e) {}
      let rawLocale = requested ? requested.split(",")[0] : Services.locale.appLocaleAsBCP47;
      let locale = rawLocale.replace("-", "_");
      let popupURL = policy.getURL("popup-fenix.html?locale=" + locale);
      let popup = new PanelPopup(extension, window.document, popupURL, false);
      // Obside: make the extension popup show the SAME chrome panel::part(content)
      // glassmorphism as the native panels. The <browser>'s canvas is opaque
      // unless it carries the XUL "transparent" attribute (PresShell), so CSS
      // transparency on the page/element alone is NOT enough — set the attribute.
      if (popup.browser) {
        popup.browser.setAttribute("transparent", "true");
      }
      popup.panel.style.setProperty("--panel-background", "transparent", "important");
      popup.setBackground = function(background) {
        this.panel.style.setProperty("--panel-background", "transparent", "important");
      };
      popup.viewNode.openPopup(anchorNode, "bottomright topleft", 0, 0, false, false);
    } catch (e) {
      Cu.reportError("ObsideAdblock showPopup error: " + e);
    }
  },

  observe(aSubject, aTopic, aData) {
    if (aTopic === "nsPref:changed" && aData === "privacy.trackingprotection.enabled") {
      this.checkState();
    }
  },

  async _initAddonManager() {
    try {
      await this._waitForAddonManager();
      this._addonReady = true;

      ObsideAdblockLazy.AddonManager.addAddonListener({
        onEnabled: (addon) => {
          if (addon.id === ObsideAdblock.EXTENSION_ID) {
            this.checkState();
          }
        },
        onDisabled: (addon) => {
          if (addon.id === ObsideAdblock.EXTENSION_ID) {
            this.checkState();
          }
        },
      });
    } catch (e) {
      Cu.reportError("ObsideAdblock _initAddonManager: " + e);
    }
  },

  async _waitForAddonManager() {
    for (let i = 0; i < 30; i++) {
      try {
        let addon = await ObsideAdblockLazy.AddonManager.getAddonByID(this.EXTENSION_ID);
        if (addon !== null) return;
      } catch (e) {}
      await new Promise(r => setTimeout(r, 500));
    }
  },

  async toggle() {
    if (this._toggling) return;
    this._toggling = true;

    try {
      let nextState = !this._enabled;

      Services.prefs.setBoolPref("privacy.trackingprotection.enabled", nextState);
      Services.prefs.setBoolPref("privacy.trackingprotection.pbmode.enabled", nextState);
      Services.prefs.setBoolPref("privacy.trackingprotection.socialtracking.enabled", nextState);
      Services.prefs.setBoolPref("privacy.trackingprotection.cryptomining.enabled", nextState);
      Services.prefs.setBoolPref("privacy.trackingprotection.fingerprinting.enabled", nextState);

      this._enabled = nextState;
      this._updateIcon();
    } catch (e) {
      console.error("ObsideAdblock toggle error: ", e);
      Cu.reportError("ObsideAdblock toggle: " + e);
    } finally {
      this._toggling = false;
    }
  },

  _updateIcon() {
    const icon = document.getElementById("obside-adblock-icon");
    if (!icon) return;

    const container = document.getElementById("obside-adblock-toggle");
    const isTR = ((Services.locale.appLocalesAsBCP47 || [])[0] || "").startsWith("tr");

    if (this._enabled) {
      icon.setAttribute("src", "chrome://browser/skin/shield-check.svg");
      container?.classList.remove("disabled");
      container?.setAttribute("tooltiptext", isTR ? "Obside Adblock & Koruması: Açık (Sağ tık: Detaylar)" : "Obside Adblock & Protection: On (Right-click: Details)");
    } else {
      icon.setAttribute("src", "chrome://browser/skin/shield-x.svg");
      container?.classList.add("disabled");
      container?.setAttribute("tooltiptext", isTR ? "Obside Adblock & Koruması: Kapalı (Sağ tık: Detaylar)" : "Obside Adblock & Protection: Off (Right-click: Details)");
    }
  },

  checkState() {
    try {
      // Read the global Firefox tracking protection preference
      let tpEnabled = Services.prefs.getBoolPref("privacy.trackingprotection.enabled", true);
      this._enabled = tpEnabled;
      this._updateIcon();
    } catch (e) {
      Cu.reportError("ObsideAdblock checkState: " + e);
    }
  },
};

window.addEventListener("load", () => {
  setTimeout(() => ObsideAdblock.init(), 500);
}, { once: true });
window.addEventListener("unload", () => {
  try {
    Services.prefs.removeObserver("privacy.trackingprotection.enabled", ObsideAdblock);
  } catch (e) {}
});
