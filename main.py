from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.popup import Popup
from kivy.uix.progressbar import ProgressBar
from kivy.uix.checkbox import CheckBox
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.utils import platform
import threading, os
from pathlib import Path

from am2capcut import AMConverter
from capcut_deployer import deploy_and_open, find_capcut_package, get_capcut_draft_dir

Window.clearcolor = (0.1, 0.1, 0.15, 1)

def request_android_permissions():
    if platform != "android": return
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Settings = autoclass("android.provider.Settings")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        activity = PythonActivity.mActivity
        pkg = activity.getPackageName()
        if not Settings.canDrawOverlays(activity):
            try:
                intent = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION)
                intent.setData(Uri.parse(f"package:{pkg}"))
                activity.startActivity(intent)
            except Exception: pass
    except Exception: pass

class MainLayout(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", padding=20, spacing=12, **kw)
        self.xml_path = None
        self.out_dir = None
        self.auto_deploy = True

        self.add_widget(Label(text="AM to CapCut Converter", font_size=24, bold=True, size_hint=(1, 0.08)))
        self.lbl_capcut = Label(text=self._detect_capcut(), size_hint=(1, 0.06), color=(0.3, 0.9, 0.5, 1))
        self.add_widget(self.lbl_capcut)

        self.btn_xml = Button(text="Pilih XML Alight Motion", size_hint=(1, 0.12))
        self.btn_xml.bind(on_press=self.pick_xml)
        self.add_widget(self.btn_xml)

        self.lbl_xml = Label(text="Belum dipilih", size_hint=(1, 0.06), color=(0.7, 0.7, 0.7, 1))
        self.add_widget(self.lbl_xml)

        row = BoxLayout(orientation="horizontal", size_hint=(1, 0.08), spacing=10)
        row.add_widget(Label(text="Auto-install ke CapCut", size_hint=(0.7, 1)))
        self.chk = CheckBox(active=True, size_hint=(0.3, 1))
        self.chk.bind(active=self._on_chk)
        row.add_widget(self.chk)
        self.add_widget(row)

        self.progress = ProgressBar(max=100, size_hint=(1, 0.06))
        self.add_widget(self.progress)
        self.lbl_status = Label(text="", size_hint=(1, 0.08))
        self.add_widget(self.lbl_status)

        self.btn_convert = Button(text="KONVERSI & INSTALL", size_hint=(1, 0.16), background_color=(0.2, 0.7, 0.4, 1), bold=True)
        self.btn_convert.bind(on_press=self.do_convert)
        self.add_widget(self.btn_convert)

        self.lbl_path = Label(text=f"Target: {get_capcut_draft_dir() or 'CapCut tidak terdeteksi'}", size_hint=(1, 0.1), color=(0.5, 0.5, 0.5, 1), text_size=(Window.width - 40, None), halign="left")
        self.add_widget(self.lbl_path)

    def _detect_capcut(self):
        pkg = find_capcut_package()
        return f"CapCut terdeteksi: {pkg}" if pkg else "CapCut tidak terdeteksi (install dulu)"

    def _on_chk(self, cb, val): self.auto_deploy = val

    def pick_xml(self, *a):
        fc = FileChooserListView(filters=["*.xml"], path=self._default_path())
        popup = Popup(title="Pilih XML", content=fc, size_hint=(0.95, 0.95))
        btn = Button(text="Pilih", size_hint=(1, 0.12))
        fc.add_widget(btn)
        btn.bind(on_press=lambda *_: (self._on_xml(fc.selection[0] if fc.selection else None), popup.dismiss()))
        popup.open()

    def _default_path(self):
        return "/storage/emulated/0/" if platform == "android" else str(Path.home())

    def _on_xml(self, path):
        self.xml_path = path
        self.lbl_xml.text = os.path.basename(path) if path else "Belum dipilih"

    def do_convert(self, *a):
        if not self.xml_path:
            self.lbl_status.text = "Pilih XML dulu"
            return
        base = os.path.splitext(os.path.basename(self.xml_path))[0]
        self.out_dir = os.path.join(self._default_path(), "AM2CapCut_Output", base)
        self.btn_convert.disabled = True
        self.lbl_status.text = "Mengkonversi..."
        self.progress.value = 20
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            conv = AMConverter(self.xml_path)
            out, draft, report = conv.convert(self.out_dir)
            Clock.schedule_once(lambda dt: self._set_progress(60, "Konversi selesai"), 0)
            if self.auto_deploy:
                Clock.schedule_once(lambda dt: self._set_progress(70, "Install ke CapCut..."), 0)
                ok, msg = deploy_and_open(str(out), overwrite=True)
                if ok:
                    Clock.schedule_once(lambda dt: self._done(f"SUKSES!\n\n{msg}\n\nStats: {report['shapes']} shapes, {report['images']} images, {report['beats']} beats", True), 0)
                else:
                    Clock.schedule_once(lambda dt: self._done(f"Konversi sukses tapi deploy gagal:\n{msg}\n\nFolder draft: {out}", False), 0)
            else:
                Clock.schedule_once(lambda dt: self._done(f"Konversi selesai!\nFolder: {out}\n\nSalin manual ke:\n{get_capcut_draft_dir() or 'Android/data/com.lemon.lvoverseas/files/draft/'}", True), 0)
        except Exception:
            import traceback
            err = traceback.format_exc()
            Clock.schedule_once(lambda dt: self._done(f"Error:\n{err}", False), 0)

    def _set_progress(self, val, msg):
        self.progress.value = val
        self.lbl_status.text = msg

    def _done(self, msg, ok):
        self.progress.value = 100 if ok else 0
        self.btn_convert.disabled = False
        self.lbl_status.text = msg.splitlines()[0]
        content = BoxLayout(orientation="vertical", spacing=10, padding=10)
        scroll = ScrollView()
        scroll.add_widget(Label(text=msg, text_size=(Window.width * 0.8, None), halign="left", valign="top"))
        content.add_widget(scroll)
        btn = Button(text="OK", size_hint=(1, 0.15))
        content.add_widget(btn)
        popup = Popup(title="Hasil", content=content, size_hint=(0.9, 0.7))
        btn.bind(on_press=popup.dismiss)
        popup.open()

class AM2CapCutApp(App):
    def on_start(self): request_android_permissions()
    def build(self): return MainLayout()

if __name__ == "__main__":
    AM2CapCutApp().run()
