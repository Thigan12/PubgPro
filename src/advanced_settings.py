from PyQt5.QtCore import QObject, Qt
from PyQt5.QtWidgets import QPushButton

class AdvancedSettings(QObject):
    def __init__(self, window):
        super(AdvancedSettings, self).__init__()
        self.ui = window.ui
        self.app = window
        self.init_ui_logic()

    def init_ui_logic(self):
        # Exclusive selection for Aim Assist buttons
        self.ui.aim_enable_btn.clicked.connect(lambda: self.aim_selection("Enable"))
        self.ui.aim_strong_btn.clicked.connect(lambda: self.aim_selection("Strong"))
        self.ui.aim_disable_btn.clicked.connect(lambda: self.aim_selection("Disable"))

        # Exclusive selection for Hit Effect buttons
        for btn in self.ui.hit_btns:
            btn.clicked.connect(lambda checked, b=btn: self.hit_selection(b))

        # Apply button connection
        self.ui.apply_adv_btn.clicked.connect(self.apply_advanced_settings)
        
        # Disable all until connected
        self.set_enabled(False)
        self.load_local_choices()

    def load_local_choices(self):
        """Pre-load last used choices for sliders and toggles."""
        self.ui.tpp_slider.setValue(int(self.app.get_persistent_setting("adv_tpp", 80)))
        self.ui.sprint_slider.setValue(int(self.app.get_persistent_setting("adv_sprint", 50)))
        self.ui.hit_intensity_slider.setValue(int(self.app.get_persistent_setting("adv_hit_intensity", 100)))
        self.ui.gen_sens_slider.setValue(int(self.app.get_persistent_setting("adv_gen_sens", 100)))
        self.ui.ads_sens_slider.setValue(int(self.app.get_persistent_setting("adv_ads_sens", 100)))

    def save_local_choices(self):
        """Save current choices locally."""
        self.app.save_persistent_setting("adv_tpp", self.ui.tpp_slider.value())
        self.app.save_persistent_setting("adv_sprint", self.ui.sprint_slider.value())
        self.app.save_persistent_setting("adv_hit_intensity", self.ui.hit_intensity_slider.value())
        self.app.save_persistent_setting("adv_gen_sens", self.ui.gen_sens_slider.value())
        self.app.save_persistent_setting("adv_ads_sens", self.ui.ads_sens_slider.value())

    def set_enabled(self, enabled):
        self.ui.aim_enable_btn.setEnabled(enabled)
        self.ui.aim_strong_btn.setEnabled(enabled)
        self.ui.aim_disable_btn.setEnabled(enabled)
        self.ui.gen_sens_slider.setEnabled(enabled)
        self.ui.ads_sens_slider.setEnabled(enabled)
        self.ui.sprint_slider.setEnabled(enabled)
        self.ui.tpp_slider.setEnabled(enabled)
        self.ui.hit_intensity_slider.setEnabled(enabled)
        for btn in self.ui.hit_btns:
            btn.setEnabled(enabled)
        self.ui.apply_adv_btn.setEnabled(enabled)

    def aim_selection(self, mode):
        self.ui.aim_enable_btn.setChecked(mode == "Enable")
        self.ui.aim_strong_btn.setChecked(mode == "Strong")
        self.ui.aim_disable_btn.setChecked(mode == "Disable")

    def hit_selection(self, clicked_btn):
        for btn in self.ui.hit_btns:
            btn.setChecked(btn is clicked_btn)

    def load_settings(self):
        # Called after game connection
        self.set_enabled(True)
        
        # We only update the UI from the device IF the device state is "Custom/Modified".
        # If the device state is "Default", we keep the user's local choice in the UI.
        # This prevents the tool from "Auto-Changing" the user's setup to defaults on every connection.

        # Load Aim Assist
        aim = self.app.get_aim_assist()
        if aim != "Disable":
            self.aim_selection(aim)
        
        # Load View Settings (Only if non-default)
        tpp = self.app.get_tpp_view()
        if tpp != 80: self.ui.tpp_slider.setValue(tpp)
        
        sprint = self.app.get_sprint_sensitivity()
        if sprint != 50: self.ui.sprint_slider.setValue(sprint)
        
        intensity = self.app.get_hit_intensity()
        if intensity != 100: self.ui.hit_intensity_slider.setValue(intensity)
        
        gen = self.app.get_gen_sensitivity()
        if gen != 100: self.ui.gen_sens_slider.setValue(gen)
        
        ads = self.app.get_ads_sensitivity()
        if ads != 100: self.ui.ads_sens_slider.setValue(ads)
        
        # Load Hit Effect
        effect = self.app.get_hit_effect()
        if effect != "GREEN":
            for btn in self.ui.hit_btns:
                if btn.text() == effect:
                    self.hit_selection(btn)
                    break

    def apply_advanced_settings(self):
        self.app.show_status_message("Applying Advanced Settings...")
        
        # Aim Assist
        aim_val = "Disable"
        if self.ui.aim_enable_btn.isChecked(): aim_val = "Enable"
        elif self.ui.aim_strong_btn.isChecked(): aim_val = "Strong"
        
        self.app.set_aim_assist(aim_val)
        
        # Hit Effect
        hit_val = "GREEN"
        for btn in self.ui.hit_btns:
            if btn.isChecked():
                hit_val = btn.text()
                break
        self.app.set_hit_effect(hit_val)
        self.app.set_hit_intensity(self.ui.hit_intensity_slider.value())
        
        # Sliders
        self.app.set_tpp_view(self.ui.tpp_slider.value())
        self.app.set_sprint_sensitivity(self.ui.sprint_slider.value())
        self.app.set_sensitivity_override(
            self.ui.gen_sens_slider.value(),
            self.ui.ads_sens_slider.value()
        )
        
        # Save choices locally first so they are remembered even if push fails
        self.save_local_choices()
        
        # Apply through existing flow
        self.app.save_graphics_file()
        if self.app.push_active_shadow_file():
            self.app.show_status_message("Advanced tweaks applied! Restart game to see effect.", 5)
        else:
            self.app.show_status_message("Failed to push settings. Check ADB.", 5)
