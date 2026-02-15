from PyQt5.QtCore import QObject, Qt
from PyQt5.QtWidgets import QPushButton

class AndroidOptimizer(QObject):
    def __init__(self, window):
        super(AndroidOptimizer, self).__init__()
        self.ui = window.ui
        self.app = window
        self.init_ui_logic()

    def init_ui_logic(self):
        # Apply button connection
        self.ui.apply_opt_btn.clicked.connect(self.apply_optimizations)
        
        # Disable all until connected
        self.set_enabled(False)
        
        # Load local choices if any (before connection)
        self.load_local_choices()

    def load_local_choices(self):
        """Loads states from local QSettings before device connection."""
        buttons = {
            "opt_anim": self.ui.opt_anim_btn, "opt_gpu": self.ui.opt_gpu_btn,
            "opt_hw": self.ui.opt_hw_btn, "opt_playstore": self.ui.opt_playstore_btn,
            "opt_sync": self.ui.opt_sync_btn, "opt_cache": self.ui.opt_cache_btn,
            "opt_120fps": self.ui.opt_120fps_btn, "opt_gms": self.ui.opt_gms_btn,
            "opt_location": self.ui.opt_location_btn, "opt_airplane": self.ui.opt_airplane_btn,
            "opt_input": self.ui.opt_input_btn, "opt_throttle": self.ui.opt_throttle_btn
        }
        for key, btn in buttons.items():
            saved_val = self.app.get_persistent_setting(key)
            if saved_val is not None:
                btn.setChecked(saved_val == "true" or saved_val is True)

    def save_local_choices(self):
        """Saves current UI states to local QSettings."""
        buttons = {
            "opt_anim": self.ui.opt_anim_btn, "opt_gpu": self.ui.opt_gpu_btn,
            "opt_hw": self.ui.opt_hw_btn, "opt_playstore": self.ui.opt_playstore_btn,
            "opt_sync": self.ui.opt_sync_btn, "opt_cache": self.ui.opt_cache_btn,
            "opt_120fps": self.ui.opt_120fps_btn, "opt_gms": self.ui.opt_gms_btn,
            "opt_location": self.ui.opt_location_btn, "opt_airplane": self.ui.opt_airplane_btn,
            "opt_input": self.ui.opt_input_btn, "opt_throttle": self.ui.opt_throttle_btn
        }
        for key, btn in buttons.items():
            self.app.save_persistent_setting(key, btn.isChecked())

    def load_settings(self):
        """Loads and updates UI states for Android optimizations from the device."""
        if not self.app.is_adb_working:
            return
            
        self.set_enabled(True)
        
        # We only update the UI from the device IF the device state is "Active/Modified" (True).
        # If the device state is "Default/Off", we keep the user's local choice in the UI.
        # This prevents the tool from "Auto-Changing" the user's setup to 'Off' on every connection.

        # 1. System Turbo
        if self.app.android_get_animations(): self.ui.opt_anim_btn.setChecked(True)
        if self.app.android_get_gpu_rendering(): self.ui.opt_gpu_btn.setChecked(True)
        # Note: HW Overlays is hard to get, so we trust local/user choice
        
        # 2. Background Control
        if self.app.android_is_app_frozen("com.android.vending"): self.ui.opt_playstore_btn.setChecked(True)
        if not self.app.android_get_sync(): self.ui.opt_sync_btn.setChecked(True) # Toggle is "Stop Sync"
        
        # 3. Clean & Boost
        if self.app.android_get_120fps_status(): self.ui.opt_120fps_btn.setChecked(True)
        
        # Check properties for Input & Throttle
        res_input = self.app._safe_adb_shell("getprop windowsmgr.max_events_per_sec")
        if res_input == "240": self.ui.opt_input_btn.setChecked(True)
        
        res_throttle = self.app._safe_adb_shell("getprop thermald.disable")
        if res_throttle == "1": self.ui.opt_throttle_btn.setChecked(True)
        
        # 4. Services
        if self.app.android_is_app_frozen("com.google.android.gms"): self.ui.opt_gms_btn.setChecked(True)
        if self.app.android_is_app_frozen("com.android.location.fused"): self.ui.opt_location_btn.setChecked(True)
        if self.app.android_get_airplane_mode(): self.ui.opt_airplane_btn.setChecked(True)

    def set_enabled(self, enabled):
        # Toggles
        buttons = [
            self.ui.opt_anim_btn, self.ui.opt_gpu_btn, self.ui.opt_hw_btn,
            self.ui.opt_playstore_btn, self.ui.opt_sync_btn, self.ui.opt_limit_btn,
            self.ui.opt_cache_btn, self.ui.opt_120fps_btn, self.ui.opt_ram_btn,
            self.ui.opt_input_btn, self.ui.opt_throttle_btn,
            self.ui.opt_gms_btn, self.ui.opt_location_btn, self.ui.opt_airplane_btn
        ]
        for btn in buttons:
            btn.setEnabled(enabled)
        
        # Apply Button
        self.ui.apply_opt_btn.setEnabled(enabled)

    def apply_optimizations(self):
        if not self.app.is_adb_working:
            self.app.show_status_message("Error: Not connected to Gameloop ADB!", 5)
            self.set_enabled(False)
            return

        self.app.show_status_message("Optimizing Android System...", 10)
        self.ui.apply_opt_btn.setEnabled(False)
        self.ui.apply_opt_btn.setText("APPLYING...")
        
        try:
            # 1. System Turbo
            if self.ui.opt_anim_btn.isChecked(): self.app.android_set_animations(0)
            if self.ui.opt_gpu_btn.isChecked(): self.app.android_set_gpu_rendering(True)
            if self.ui.opt_hw_btn.isChecked(): self.app.android_set_hw_overlays(False)
                
            # 2. Background Control
            if self.ui.opt_playstore_btn.isChecked(): self.app.android_freeze_app("com.android.vending")
            if self.ui.opt_sync_btn.isChecked(): self.app.android_set_sync(False)
            if self.ui.opt_limit_btn.isChecked(): self.app.android_set_background_limit(0)
                
            # 3. Clean & Boost
            if self.ui.opt_cache_btn.isChecked(): self.app.android_clear_caches()
            if self.ui.opt_120fps_btn.isChecked(): self.app.android_lock_120fps()
            if self.ui.opt_ram_btn.isChecked(): self.app.android_ram_boost()
            if self.ui.opt_input_btn.isChecked(): self.app.android_optimize_input()
            if self.ui.opt_throttle_btn.isChecked(): self.app.android_disable_throttling()

            # 4. Services Debloat
            if self.ui.opt_gms_btn.isChecked(): self.app.android_disable_gms()
            if self.ui.opt_location_btn.isChecked(): self.app.android_disable_location()
            if self.ui.opt_airplane_btn.isChecked(): self.app.android_set_airplane_mode(True)

            self.app.show_status_message("Optimization Complete! System is now Turbo-charged.", 7)
        except Exception as e:
            self.app.show_status_message(f"Optimization Error: {e}", 5)
        
        # Always save current choices to local persistence so they are remembered next time
        self.save_local_choices() 
        
        self.ui.apply_opt_btn.setEnabled(True)
        self.ui.apply_opt_btn.setText("APPLY ALL")
