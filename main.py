# ZDKIRA UYGULAMASIDIR - STABİL SÜRÜM
import os
import json
import shutil
import glob
import datetime
import traceback

from kivy.uix.widget import Widget
from kivy.logger import Logger
from kivy.uix.filechooser import FileChooserListView
from kivy.utils import platform
from kivy.graphics import Color, RoundedRectangle, Rectangle
from kivy.uix.popup import Popup
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.switch import Switch
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.app import App
from kivy.utils import get_color_from_hex

# --- TAM EKRAN + AÇIK TEMA ---
Window.fullscreen = 'auto'
Window.clearcolor = get_color_from_hex('#F8F9FA')

def get_external_storage_path():
        if platform == 'android':
            try:
                from android.storage import primary_external_storage_path
                return primary_external_storage_path()
            except ImportError:
                return os.path.expanduser('~')
        return os.path.expanduser('~')
        
class ZDKiraApp(App):
    
    def make_rounded(self, widget, color, radius=[20,]):
        widget.background_color = (0, 0, 0, 0)
        widget.background_normal = ''
        with widget.canvas.before:
            Color(*color)
            widget.rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=radius)
        widget.bind(pos=lambda inst, val: setattr(inst.rect, 'pos', val),
                    size=lambda inst, val: setattr(inst.rect, 'size', val))

    def on_back_button(self, window, key, *args):
        if key == 27:
            self.show_exit_popup()
            return True
        return False

    def show_exit_popup(self):
        if hasattr(self, '_exit_popup') and self._exit_popup.is_open:
            return
        try:
            text_light = self.text_light
            success_color = self.success
            danger_color = self.danger
        except AttributeError:
            text_light = (1, 1, 1, 1)
            success_color = (0.15, 0.68, 0.38, 1)
            danger_color = (0.91, 0.29, 0.24, 1)

        content = BoxLayout(orientation='vertical', padding=20, spacing=20)
        content.add_widget(Label(text='Programdan çıkıyorsunuz?', font_size='18sp', color=text_light))
        
        button_layout = BoxLayout(size_hint_y=None, height=120, spacing=10)
        btn_evet = Button(text='Evet', background_color=danger_color, color=text_light)
        self.make_rounded(btn_evet, danger_color)
        btn_hayir = Button(text='Hayır', background_color=success_color, color=text_light)
        self.make_rounded(btn_hayir, success_color)
        button_layout.add_widget(btn_hayir)
        button_layout.add_widget(btn_evet)
        content.add_widget(button_layout)
        
        self._exit_popup = Popup(title='Çıkış Onayı', content=content, size_hint=(0.7, 0.4), auto_dismiss=False)
        
        def cikis_yap(instance):
            self._exit_popup.dismiss()
            App.get_running_app().stop()

        def iptal_et(instance):
            self._exit_popup.dismiss()
            if hasattr(self, '_exit_popup'):
                del self._exit_popup

        btn_evet.bind(on_press=cikis_yap)
        btn_hayir.bind(on_press=iptal_et)
        
        def on_dismiss(instance):
            if hasattr(self, '_exit_popup'):
                del self._exit_popup
        self._exit_popup.bind(on_dismiss=on_dismiss)
        self._exit_popup.open()

    def load_data(self):
        eski_yol = "ZDkiraYDK.json"
        self.data_file = os.path.join(self.user_data_dir, "ZDkiraYDK.json")
        try:
            os.makedirs(self.user_data_dir, exist_ok=True)
            if not os.path.exists(self.data_file) and os.path.exists(eski_yol):
                shutil.copy(eski_yol, self.data_file)
        except Exception as e:
            Logger.error(f"Veri dosyası taşıma hatası: {e}")
        self.data = {"mulkler": [], "kiracilar": []}
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)
                    if isinstance(loaded_data, dict):
                        self.data.update(loaded_data)
                        
                        # Eski verilere kisi_id ekle
                        for k in self.data.get("kiracilar", []):
                            if "kisi_id" not in k:
                                k["kisi_id"] = f"{k.get('ad_soyad')}_{k.get('mulk_ad')}"
                        
            except Exception as e:
                Logger.error(f"Veri yükleme hatası: {e}")
        self.auto_backup = self.data.get('auto_backup', False)
        self.backup_interval = self.data.get('backup_interval', 1)
        self.last_backup_date = self.data.get('last_backup_date', '')
        self.backup_path = self.data.get('backup_path', '')

    def save_data(self):
        self.data["backup_path"] = self.backup_path
        self.data['auto_backup'] = self.auto_backup
        self.data['backup_interval'] = self.backup_interval
        self.data['last_backup_date'] = self.last_backup_date
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=4)

    def request_android_permissions(self):
        if platform != 'android':
            return
        try:
            from android.permissions import request_permissions, Permission
            request_permissions([Permission.READ_EXTERNAL_STORAGE,
                                 Permission.WRITE_EXTERNAL_STORAGE])
            from jnius import autoclass
            if autoclass('android.os.Build$VERSION').SDK_INT >= 30:
                Env = autoclass('android.os.Environment')
                if not Env.isExternalStorageManager():
                    Intent = autoclass('android.content.Intent')
                    Settings = autoclass('android.provider.Settings')
                    Uri = autoclass('android.net.Uri')
                    act = autoclass('org.kivy.android.PythonActivity').mActivity
                    i = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                               Uri.parse('package:' + act.getPackageName()))
                    act.startActivity(i)
        except Exception as e:
            Logger.error(f"İzin isteme hatası: {e}")

    def build(self):
        # Kısa basma ve uzun basma değişkenleri
        self._cikis_press_timer = [None]
        self._cikis_long_fired = [False]

        try:
            self.request_android_permissions()
            self.load_data()
            
            self.header_bg = get_color_from_hex('#3498DB')
            self.text_dark = get_color_from_hex('#2C3E50')
            self.text_light = get_color_from_hex('#FFFFFF')
            self.primary = get_color_from_hex('#2980B9')
            self.secondary = get_color_from_hex('#3498DB')
            self.success = get_color_from_hex('#27AE60')
            self.danger = get_color_from_hex('#E74C3C')
            self.warning = get_color_from_hex('#F39C12')
            self.accent_color = get_color_from_hex('#1ABC9C')
            
            Window.bind(on_keyboard=self.on_back_button)
            
            self.main_layout = FloatLayout()
            self.create_main_screen()
            
            Clock.schedule_once(self.check_auto_backup, 5)
            return self.main_layout
        except Exception as e:
            Logger.error(f"Build hatası: {e}")
            Logger.error(traceback.format_exc())
            return Label(text=f"HATA: {str(e)}", color=(1,0,0,1))

    def go_back(self, instance):
        self.main_layout.clear_widgets()
        self.create_main_screen()

    def _start_long_press_timer(self, instance):
        self._cikis_long_fired[0] = False
        self._cikis_press_timer[0] = Clock.schedule_once(lambda dt: self._trigger_long_press_exit(instance), 1.0)

    def _cancel_long_press_timer(self, instance):
        if self._cikis_press_timer[0] is not None:
            self._cikis_press_timer[0].cancel()
            self._cikis_press_timer[0] = None
        if not self._cikis_long_fired[0]:
            App.get_running_app().stop()

    def _trigger_long_press_exit(self, instance):
        self._cikis_long_fired[0] = True
        self._cikis_press_timer[0] = None
        try:
            path = '/storage/emulated/0/ZDdrive/ZDMenu/'
            file_path = os.path.join(path, 'ZDmenu.py')
            os.chdir(path)
            root = App.get_running_app().root
            if root:
                root.clear_widgets()
            
            new_globals = {'__name__': '__main__', '__file__': file_path}
            new_globals.update(globals())
            
            with open(file_path, 'r', encoding='utf-8') as f:
                exec(f.read(), new_globals)
        except Exception as e:
            content = BoxLayout(orientation='vertical', padding=10)
            content.add_widget(Label(text=f"Hata: {str(e)}"))
            btn_kapat = Button(text='Kapat', size_hint_y=None, height=50)
            popup = Popup(title='Çalıştırma Hatası', content=content, size_hint=(0.8, 0.4))
            btn_kapat.bind(on_press=popup.dismiss)
            content.add_widget(btn_kapat)
            popup.open()

#3
    def create_main_screen(self):
        self.main_layout.clear_widgets()
        
        header = Label(text='ZD KİRA TAKİP', size_hint=(0.9, 0.12), pos_hint={'x': 0.05, 'top': 0.95},
                       color=self.text_light, bold=True, font_size='20sp', halign='center')
        with header.canvas.before:
            Color(*self.header_bg)
            self.header_rect = RoundedRectangle(pos=header.pos, size=header.size, radius=[20,])
        header.bind(pos=lambda inst, val: setattr(self.header_rect, 'pos', val),
                    size=lambda inst, val: setattr(self.header_rect, 'size', val))
        self.main_layout.add_widget(header)
    
        buttons = [
            ("KİRALANAN\nEkle", self.open_mulk_ekle, self.primary),
            ("KİRACI\nEkle", self.open_kiraci_ekle, self.secondary),
            ("KİRA\nAl", self.open_kira_al, self.success),
            ("KİRA\nARTIŞ", self.open_artis_hesapla, self.accent_color),
            ("ÖDEMELER", self.open_odemeler, self.primary),
            ("YEDEK", self.open_yedek, self.warning),
            ("ÇIKIŞ", None, self.danger),
            ("KİRACILAR", self.open_kiraci_liste, self.secondary)
        ]
    
        for i, (text, callback, color) in enumerate(buttons):
            row = i // 2
            col = i % 2
            x = 0.05 if col == 0 else 0.55
            y = 0.70 - row * 0.15
            btn = Button(text=text, size_hint=(0.4, 0.12), pos_hint={'x': x, 'y': y},
                         color=self.text_light, font_size='18sp', bold=True, halign='center',
                         background_color=(0,0,0,0), background_normal='')
            with btn.canvas.before:
                Color(*color)
                btn.rect = RoundedRectangle(pos=btn.pos, size=btn.size, radius=[20,])
            btn.bind(pos=lambda inst, val: setattr(inst.rect, 'pos', val),
                     size=lambda inst, val: setattr(inst.rect, 'size', val))
            if text == "ÇIKIŞ":
                btn.bind(on_press=self._start_long_press_timer, on_release=self._cancel_long_press_timer)
            else:
                btn.bind(on_press=callback)
            self.main_layout.add_widget(btn)
    
    def ay_farki_hesapla(self, bas_ay, bas_yil, bit_ay, bit_yil):
        try:
            if bas_yil == bit_yil:
                return bit_ay - bas_ay + 1
            else:
                return (12 - bas_ay + 1) + bit_ay + (12 * (bit_yil - bas_yil - 1))
        except:
            return 0
    
    def kira_durumu_renk(self, bitis_tarihi_str):
        try:
            gun, ay, yil = map(int, bitis_tarihi_str.split('.'))
            yil += 2000 if yil < 50 else 1900
            bitis = datetime.date(yil, ay, gun)
            bugun = datetime.date.today()
            fark = (bitis - bugun).days
            if fark <= 30:
                return self.danger
            elif fark <= 60:
                return self.success
            else:
                return None
        except:
            return None
#4
    def open_artis_hesapla(self, instance):
        self.main_layout.clear_widgets()
        self.create_artis_hesapla_screen()
    
    def create_artis_hesapla_screen(self):
        layout = FloatLayout()
        
        # Başlık
        title = Label(text='KİRA ARTİŞ HESAPLAMA', size_hint=(0.9, 0.08), pos_hint={'x': 0.05, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        
        # Eski Kira
        layout.add_widget(Label(text='Eski Kira (TL):', size_hint=(0.35, 0.06), pos_hint={'x': 0.05, 'y': 0.82},
                                color=self.text_dark, font_size='16sp', halign='left'))
        self.eski_kira_input = TextInput(multiline=False, input_filter='float', size_hint=(0.55, 0.06),
                                         pos_hint={'x': 0.40, 'y': 0.82}, hint_text='0', font_size='20sp',
                                         halign='center', padding=[10,20,10,10])
        layout.add_widget(self.eski_kira_input)
        
        # Artış Yüzdesi
        layout.add_widget(Label(text='Artış Yüzdesi (%):', size_hint=(0.35, 0.06), pos_hint={'x': 0.05, 'y': 0.72},
                                color=self.text_dark, font_size='16sp', halign='left'))
        self.artis_yuzde_input = TextInput(multiline=False, input_filter='float', size_hint=(0.55, 0.06),
                                           pos_hint={'x': 0.40, 'y': 0.72}, hint_text='0', font_size='20sp',
                                           halign='center', padding=[10,20,10,10])
        layout.add_widget(self.artis_yuzde_input)
        
        # Yeni Kira
        layout.add_widget(Label(text='Yeni Kira (TL):', size_hint=(0.35, 0.06), pos_hint={'x': 0.05, 'y': 0.62},
                                color=self.text_dark, font_size='16sp', halign='left'))
        self.yeni_kira_input = TextInput(multiline=False, input_filter='float', size_hint=(0.55, 0.06),
                                         pos_hint={'x': 0.40, 'y': 0.62}, hint_text='0', font_size='20sp',
                                         halign='center', padding=[10,20,10,10])
        layout.add_widget(self.yeni_kira_input)
        
        # Bilgi etiketi
        self.bilgi_label = Label(text='İki alanı doldurun, üçüncüsü otomatik hesaplanır', 
                                 size_hint=(0.9, 0.05), pos_hint={'x': 0.05, 'y': 0.53},
                                 color=self.accent_color, font_size='14sp', halign='center')
        layout.add_widget(self.bilgi_label)
        
        # Hesapla Butonu
        btn_hesapla = Button(text='HESAPLA', size_hint=(0.4, 0.10), pos_hint={'x': 0.05, 'y': 0.40},
                             color=self.text_light, font_size='20sp', bold=True, background_color=self.success)
        self.make_rounded(btn_hesapla, self.success)
        btn_hesapla.bind(on_press=self.artis_hesapla)
        layout.add_widget(btn_hesapla)
        
        # Temizle Butonu
        btn_temizle = Button(text='TEMİZLE', size_hint=(0.4, 0.10), pos_hint={'x': 0.55, 'y': 0.40},
                             color=self.text_light, font_size='20sp', bold=True, background_color=self.warning)
        self.make_rounded(btn_temizle, self.warning)
        btn_temizle.bind(on_press=self.artis_temizle)
        layout.add_widget(btn_temizle)
        
        # Geri Butonu
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.35, 'y': 0.02},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        
        self.main_layout.add_widget(layout)
    
    def artis_hesapla(self, instance):
        try:
            eski_text = self.eski_kira_input.text.strip()
            yuzde_text = self.artis_yuzde_input.text.strip()
            yeni_text = self.yeni_kira_input.text.strip()
            
            # Eski Kira ve Yüzde girilmişse Yeni Kira'yı hesapla
            if eski_text and yuzde_text:
                eski = float(eski_text)
                yuzde = float(yuzde_text)
                yeni = eski * (1 + yuzde / 100)
                self.yeni_kira_input.text = f"{yeni:.2f}"
                self.bilgi_label.text = f"Hesaplandı: {eski:.2f} + %{yuzde:.2f} = {yeni:.2f}"
                self.bilgi_label.color = self.success
            
            # Eski Kira ve Yeni Kira girilmişse Yüzde'yi hesapla
            elif eski_text and yeni_text:
                eski = float(eski_text)
                yeni = float(yeni_text)
                if eski > 0:
                    yuzde = ((yeni - eski) / eski) * 100
                    self.artis_yuzde_input.text = f"{yuzde:.2f}"
                    self.bilgi_label.text = f"Hesaplandı: {eski:.2f} -> {yeni:.2f} (%{yuzde:.2f})"
                    self.bilgi_label.color = self.success
                else:
                    self.bilgi_label.text = "Eski kira 0 olamaz!"
                    self.bilgi_label.color = self.danger
            
            # Yüzde ve Yeni Kira girilmişse Eski Kira'yı hesapla
            elif yuzde_text and yeni_text:
                yuzde = float(yuzde_text)
                yeni = float(yeni_text)
                if yuzde != -100:
                    eski = yeni / (1 + yuzde / 100)
                    self.eski_kira_input.text = f"{eski:.2f}"
                    self.bilgi_label.text = f"Hesaplandı: {eski:.2f} + %{yuzde:.2f} = {yeni:.2f}"
                    self.bilgi_label.color = self.success
                else:
                    self.bilgi_label.text = "Yüzde -100 olamaz!"
                    self.bilgi_label.color = self.danger
            else:
                self.bilgi_label.text = "Lütfen en az iki alanı doldurun!"
                self.bilgi_label.color = self.danger
                
        except ValueError:
            self.bilgi_label.text = "Geçerli sayılar girin!"
            self.bilgi_label.color = self.danger
        except Exception as e:
            self.bilgi_label.text = f"Hata: {str(e)}"
            self.bilgi_label.color = self.danger
    
    def artis_temizle(self, instance):
        self.eski_kira_input.text = ""
        self.artis_yuzde_input.text = ""
        self.yeni_kira_input.text = ""
        self.bilgi_label.text = "İki alanı doldurun, üçüncüsü otomatik hesaplanır"
        self.bilgi_label.color = self.accent_color
#5
    def open_odemeler(self, instance):
        self.main_layout.clear_widgets()
        self.create_odemeler_screen()
    
    def create_odemeler_screen(self):
        layout = FloatLayout()
        
        # Başlık
        title = Label(text='ÖDEME DOSYALARI', size_hint=(0.9, 0.08), pos_hint={'x': 0.05, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        
        # Klasör yolu gösterimi
        odeme_dir = self.get_odeme_dizini()
        self.odeme_path_label = Label(text=f'Klasör: {odeme_dir}', size_hint=(0.9, 0.04), 
                                      pos_hint={'x': 0.05, 'y': 0.90},
                                      color=self.accent_color, font_size='12sp', halign='center')
        layout.add_widget(self.odeme_path_label)
        
        # FileChooser
        filechooser = FileChooserListView(
            path=odeme_dir,
            size_hint=(0.9, 0.68),
            pos_hint={'x': 0.05, 'y': 0.18}
        )

        # Liste yazılarını koyu renge boya (Name/Size başlığı, ../ ve dosya adları)
        import re
        boyut_deseni = re.compile(r'^\d+([.,]\d+)?\s*(B|KB|MB|GB|TB|bytes?)$', re.IGNORECASE)

        def listeyi_boya(*args):
            for w in filechooser.walk():
                if isinstance(w, Button):
                    continue
                if isinstance(w, Label):
                    # "Size" başlığını ve dosya boyutu sütununu gizle
                    if w.text == 'Size':
                        w.text = ''
                        w.size_hint_x = None
                        w.width = 0
                        w.opacity = 0
                        continue
                    w.color = self.text_dark
                    # Dosya satırlarındaki boyut etiketini ("247 KB") gizle
                    if boyut_deseni.match((w.text or '').strip()):
                        w.text = ''
                        w.size_hint_x = None
                        w.width = 0
                        w.opacity = 0
            # Alt butonların yazı rengini sabit beyaz tut
            for b in (btn_whatsapp, btn_geri):
                b.color = self.text_light

        def boya_planla(*args):
            Clock.schedule_once(listeyi_boya, 0)

        filechooser.bind(
            path=boya_planla,
            on_entry_added=boya_planla,
            on_subentry_to_entry=boya_planla,
            on_entries_cleared=boya_planla
        )
        Clock.schedule_once(listeyi_boya, 0)
        Clock.schedule_once(listeyi_boya, 0.3)

        # Ekran açıkken yazıları düzenli kontrol et, ekrandan çıkılınca dur
        def periyodik_boya(dt):
            if filechooser.get_root_window() is None:
                return False
            listeyi_boya()
        Clock.schedule_interval(periyodik_boya, 0.5)

        layout.add_widget(filechooser)
        
        # Butonlar
        btn_layout = BoxLayout(size_hint=(0.9, 0.08), pos_hint={'x': 0.05, 'y': 0.05}, spacing=10)
        
        btn_whatsapp = Button(text='WhatsApp', color=self.text_light, font_size='16sp', 
                              bold=True, background_color=self.success)
        self.make_rounded(btn_whatsapp, self.success)
        
        btn_geri = Button(text='GERİ', color=self.text_light, font_size='16sp', 
                          bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        
        btn_layout.add_widget(btn_whatsapp)
        btn_layout.add_widget(btn_geri)
        layout.add_widget(btn_layout)
        
        # WhatsApp gönderme fonksiyonu
        def whatsapp_gonder(instance):
            if filechooser.selection:
                dosya = filechooser.selection[0]
                if os.path.isfile(dosya):
                    self.android_paylas(dosya)
                else:
                    self.goster_mesaj("Lütfen bir dosya seçin!")
            else:
                self.goster_mesaj("Lütfen bir dosya seçin!")
        
        btn_whatsapp.bind(on_press=whatsapp_gonder)
        btn_geri.bind(on_press=self.go_back)
        
        self.main_layout.add_widget(layout)
    
    def get_odeme_dizini(self):
        # Önce backup_path'i kontrol et
        b_path = self.backup_path
        if b_path and os.path.exists(b_path):
            odeme_dir = os.path.join(b_path, "ödemeler")
        else:
            # Uygulama klasörü içinde
            odeme_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ödemeler")
        
        # Dizin yoksa oluştur
        if not os.path.exists(odeme_dir):
            try:
                os.makedirs(odeme_dir, exist_ok=True)
            except:
                pass
        return odeme_dir
    
    def goster_mesaj(self, mesaj):
        popup = Popup(title='Bilgi', content=Label(text=mesaj), size_hint=(0.7, 0.3))
        popup.open()
    
    def android_paylas(self, dosya_yolu):
        try:
            from jnius import autoclass, cast
            # Android güvenlik politikasını devre dışı bırakan kritik kısım
            StrictMode = autoclass('android.os.StrictMode')
            VmPolicyBuilder = autoclass('android.os.StrictMode$VmPolicy$Builder')
            policy = VmPolicyBuilder().build()
            StrictMode.setVmPolicy(policy)
            
            # Paylaşım Intent'i
            Intent = autoclass('android.content.Intent')
            Uri = autoclass('android.net.Uri')
            File = autoclass('java.io.File')
            Parcelable = autoclass('android.os.Parcelable')
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
    
            uri = Uri.fromFile(File(dosya_yolu))
            intent = Intent(Intent.ACTION_SEND)
            
            # Dosya türünü belirle
            if dosya_yolu.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
                intent.setType("image/*")
            else:
                intent.setType("*/*")
            
            intent.putExtra(Intent.EXTRA_STREAM, cast(Parcelable, uri))
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            
            # WhatsApp öncelikli gönderim
            intent.setPackage("com.whatsapp")
            try:
                PythonActivity.mActivity.startActivity(intent)
            except:
                # WhatsApp yoksa seçiciyi aç
                intent.setPackage(None)
                chooser = Intent.createChooser(intent, cast('java.lang.CharSequence', 
                                            autoclass('java.lang.String')("Paylaş")))
                PythonActivity.mActivity.startActivity(chooser)
                
        except Exception as e:
            Logger.error(f"WhatsApp paylaşım hatası: {e}")
            self.goster_mesaj(f"Paylaşım hatası:\n{str(e)[:100]}")
#6
    def open_mulk_ekle(self, instance):
        self.main_layout.clear_widgets()
        self.create_mulk_ekle_screen()
    
    def create_mulk_ekle_screen(self):
        layout = FloatLayout()
        title = Label(text='KİRALANAN EKLE', size_hint=(0.8, 0.08), pos_hint={'x': 0.1, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        
        layout.add_widget(Label(text='Mülk Adı:', size_hint=(0.25, 0.08), pos_hint={'x': 0.05, 'y': 0.85},
                                color=self.text_dark, font_size='20sp', halign='right'))
        self.mulk_ad_input = TextInput(multiline=False, size_hint=(0.6, 0.06), pos_hint={'x': 0.35, 'y': 0.85},
                                       hint_text='Örn: Ev-1', font_size='16sp', halign='center', padding=[10,26,10,10])
        layout.add_widget(self.mulk_ad_input)
        
        layout.add_widget(Label(text='Kira Miktarı:', size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': 0.75},
                                color=self.text_dark, font_size='16sp', halign='right'))
        self.kira_miktar_input = TextInput(multiline=False, input_type='number', size_hint=(0.6, 0.06),
                                           pos_hint={'x': 0.35, 'y': 0.75}, hint_text='0', font_size='16sp',
                                           halign='center', padding=[10,26,10,10])
        layout.add_widget(self.kira_miktar_input)
        
        btn_kaydet = Button(text='KAYDET', size_hint=(0.3, 0.08), pos_hint={'x': 0.1, 'y': 0.60},
                            color=self.text_light, font_size='18sp', bold=True, background_color=self.success)
        self.make_rounded(btn_kaydet, self.success)
        btn_kaydet.bind(on_press=self.save_mulk)
        layout.add_widget(btn_kaydet)
        
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.6, 'y': 0.60},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        
        scroll_view = ScrollView(size_hint=(0.9, 0.5), pos_hint={'x': 0.05, 'y': 0.05})
        self.mulk_list_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=50)
        self.mulk_list_layout.bind(minimum_height=self.mulk_list_layout.setter('height'))
        scroll_view.add_widget(self.mulk_list_layout)
        layout.add_widget(scroll_view)
        
        self.main_layout.add_widget(layout)
        self.refresh_mulk_list()
    
    def save_mulk(self, instance):
        ad = self.mulk_ad_input.text.strip()
        miktar = self.kira_miktar_input.text.strip()
        if not ad or not miktar:
            Popup(title='Hata', content=Label(text='Mülk adı ve kira miktarı zorunludur!'), size_hint=(0.7, 0.3)).open()
            return
        try:
            miktar = int(miktar)
            if miktar <= 0: raise ValueError
        except:
            Popup(title='Hata', content=Label(text='Geçerli bir kira miktarı girin!'), size_hint=(0.7, 0.3)).open()
            return
        for m in self.data["mulkler"]:
            if m["ad"].lower() == ad.lower():
                Popup(title='Uyarı', content=Label(text='Bu mülk zaten kayıtlı!'), size_hint=(0.7, 0.3)).open()
                return
        self.data["mulkler"].append({"ad": ad, "kira": miktar})
        self.data["mulkler"] = sorted(self.data["mulkler"], key=lambda x: x["ad"].lower())
        self.save_data()
        self.mulk_ad_input.text = ""
        self.kira_miktar_input.text = ""
        self.refresh_mulk_list()
    
    def refresh_mulk_list(self):
        self.mulk_list_layout.clear_widgets()
        for mulk in self.data["mulkler"]:
            row = FloatLayout(size_hint_y=None, height=60)
            ad_label = Label(text=mulk["ad"], size_hint=(0.7, 1), pos_hint={'x': 0, 'y': 0},
                             color=self.text_dark, font_size='16sp', halign='left')
            row.add_widget(ad_label)
            kira_label = Label(text=str(mulk["kira"]), size_hint=(0.3, 1), pos_hint={'x': 0.7, 'y': 0},
                               color=self.accent_color, font_size='16sp', bold=True, halign='right')
            row.add_widget(kira_label)
            def on_mulk_touch(label, touch, m=mulk):
                if label.collide_point(*touch.pos):
                    self.delete_mulk_popup(m)
                    return True
                return False
            ad_label.bind(on_touch_down=on_mulk_touch)
            self.mulk_list_layout.add_widget(row)
    
    def delete_mulk_popup(self, mulk):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text=f'Silinsin mi?\nMülk: {mulk["ad"]}', halign='center', font_size='16sp'))
        btn_sil = Button(text='SİL', size_hint_y=None, height=200, background_color=self.danger)
        self.make_rounded(btn_sil, self.danger)
        btn_vazgec = Button(text='VAZGEÇ', size_hint_y=None, height=200)
        self.make_rounded(btn_vazgec, self.primary)
        content.add_widget(btn_sil)
        content.add_widget(btn_vazgec)
        popup = Popup(title='Mülk Sil', content=content, size_hint=(0.7, 0.4), auto_dismiss=False)
        def confirm_delete(instance):
            self.data["mulkler"] = [m for m in self.data["mulkler"] if m["ad"] != mulk["ad"]]
            self.save_data()
            self.refresh_mulk_list()
            popup.dismiss()
        def cancel_delete(instance):
            popup.dismiss()
        btn_sil.bind(on_press=confirm_delete)
        btn_vazgec.bind(on_press=cancel_delete)
        popup.open()
#7
    def open_kiraci_ekle(self, instance):
        self.main_layout.clear_widgets()
        self.create_kiraci_ekle_screen()
    
    def create_kiraci_ekle_screen(self):
        layout = FloatLayout()
        title = Label(text='KİRACI EKLE', size_hint=(0.8, 0.08), pos_hint={'x': 0.1, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        
        layout.add_widget(Label(text='Ad Soyad:', size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': 0.85},
                                color=self.text_dark, font_size='16sp', halign='right'))
        self.kiraci_ad_input = TextInput(multiline=False, size_hint=(0.6, 0.06), pos_hint={'x': 0.35, 'y': 0.85},
                                         hint_text='Ali Veli', font_size='16sp', halign='center', padding=[10,26,10,10])
        layout.add_widget(self.kiraci_ad_input)
        
        layout.add_widget(Label(text='Mülk Adı:', size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': 0.75},
                                color=self.text_dark, font_size='16sp', halign='right'))
        mulkler = [m["ad"] for m in self.data.get("mulkler", [])]
        if not mulkler:
            mulkler = ["(Mülk Yok)"]
        self.mulk_spinner = Spinner(text=mulkler[0], values=mulkler, size_hint=(0.6, 0.06),
                                    pos_hint={'x': 0.35, 'y': 0.75}, font_size='16sp')
        self.make_rounded(self.mulk_spinner, self.secondary)
        layout.add_widget(self.mulk_spinner)
        
        layout.add_widget(Label(text='Depozito Tutarı:', size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': 0.65},
                                color=self.text_dark, font_size='16sp', halign='right'))
        self.pesinat_tutar_input = TextInput(multiline=False, input_type='number', size_hint=(0.6, 0.06),
                                             pos_hint={'x': 0.35, 'y': 0.65}, hint_text='0', font_size='16sp',
                                             halign='center', padding=[10,26,10,10])
        layout.add_widget(self.pesinat_tutar_input)
        
        layout.add_widget(Label(text='Kira Tutarı:', size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': 0.55},
                                color=self.text_dark, font_size='16sp', halign='right'))
        self.kira_tutar_input = TextInput(multiline=False, input_type='number', size_hint=(0.6, 0.06),
                                          pos_hint={'x': 0.35, 'y': 0.55}, hint_text='0', font_size='16sp',
                                          halign='center', padding=[10,26,10,10])
        layout.add_widget(self.kira_tutar_input)
        
        y_pos = 0.45
        spacing = 0.08
        self._add_tarih_satiri(layout, "Depozito Tarihi:", y_pos, 'pesinat')
        y_pos -= spacing
        self._add_tarih_satiri(layout, "Kira Başlangıç:", y_pos, 'baslangic')
        y_pos -= spacing
        self._add_tarih_satiri(layout, "Kira Bitiş:", y_pos, 'bitis')
        
        btn_kirala = Button(text='KİRALA', size_hint=(0.25, 0.08), pos_hint={'x': 0.05, 'y': 0.01},
                            color=self.text_light, font_size='18sp', bold=True, background_color=self.success)
        self.make_rounded(btn_kirala, self.success)
        btn_kirala.bind(on_press=self.kiraci_kaydet)
        layout.add_widget(btn_kirala)
        
        btn_kiracilar = Button(text='KİRACILAR', size_hint=(0.32, 0.08), pos_hint={'x': 0.34, 'y': 0.01},
                               color=self.text_light, font_size='18sp', bold=True, background_color=self.secondary)
        self.make_rounded(btn_kiracilar, self.secondary)
        btn_kiracilar.bind(on_press=self.open_kiraci_liste)
        layout.add_widget(btn_kiracilar)
        
        btn_geri = Button(text='GERİ', size_hint=(0.25, 0.08), pos_hint={'x': 0.7, 'y': 0.01},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        
        self.main_layout.add_widget(layout)
    
    def _add_tarih_satiri(self, layout, label_text, y_pos, prefix):
        label = Label(text=label_text, size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': y_pos},
                      color=self.text_dark, font_size='16sp', halign='right')
        layout.add_widget(label)
        gun_spinner = Spinner(text='01', values=[f"{i:02}" for i in range(1,32)], 
                              size_hint=(0.12, 0.06), pos_hint={'x': 0.35, 'y': y_pos}, font_size='16sp')
        self.make_rounded(gun_spinner, self.secondary)
        ay_spinner = Spinner(text='01', values=[f"{i:02}" for i in range(1,13)], 
                             size_hint=(0.12, 0.06), pos_hint={'x': 0.48, 'y': y_pos}, font_size='16sp')
        self.make_rounded(ay_spinner, self.secondary)
        yil_spinner = Spinner(text='25', values=[f"{i:02}" for i in range(24,35)], 
                              size_hint=(0.12, 0.06), pos_hint={'x': 0.61, 'y': y_pos}, font_size='16sp')
        self.make_rounded(yil_spinner, self.secondary)
        setattr(self, f'{prefix}_gun', gun_spinner)
        setattr(self, f'{prefix}_ay', ay_spinner)
        setattr(self, f'{prefix}_yil', yil_spinner)
        layout.add_widget(gun_spinner)
        layout.add_widget(ay_spinner)
        layout.add_widget(yil_spinner)
    
    def kiraci_kaydet(self, instance):
        ad = self.kiraci_ad_input.text.strip()
        mulk = self.mulk_spinner.text
        if mulk == "(Mülk Yok)":
            Popup(title='Hata', content=Label(text='Önce bir mülk ekleyin!'), size_hint=(0.7, 0.3)).open()
            return
        try:
            pesinat = int(self.pesinat_tutar_input.text or 0)
            kira = int(self.kira_tutar_input.text or 0)
            if not ad or kira <= 0: raise ValueError
        except:
            Popup(title='Hata', content=Label(text='Geçerli veri girin!'), size_hint=(0.7, 0.3)).open()
            return
    
        pes_tarih = f"{self.pesinat_gun.text}.{self.pesinat_ay.text}.{self.pesinat_yil.text}"
        bas_tarih = f"{self.baslangic_gun.text}.{self.baslangic_ay.text}.{self.baslangic_yil.text}"
        bit_tarih = f"{self.bitis_gun.text}.{self.bitis_ay.text}.{self.bitis_yil.text}"
    
        odeme_planı = [{"tip": "ana", "aciklama": "Depozito", "tarih": pes_tarih, "tutar": pesinat, "odenen": 0}]
        ay_sayisi = self.ay_farki_hesapla(int(self.baslangic_ay.text), int(self.baslangic_yil.text),
                                          int(self.bitis_ay.text), int(self.bitis_yil.text))
        current_ay = int(self.baslangic_ay.text)
        current_yil = int(self.baslangic_yil.text)
        for i in range(ay_sayisi):
            tarih = f"{self.baslangic_gun.text}.{current_ay:02}.{current_yil:02}"
            odeme_planı.append({"tip": "ana", "aciklama": f"Kira {i+1:02}", "tarih": tarih, "tutar": kira, "odenen": 0, "id": f"ana_{i+1}_{tarih}"})
            current_ay += 1
            if current_ay > 12:
                current_ay = 1
                current_yil += 1
    
        yeni_kiraci = {
            "ad_soyad": ad, "mulk_ad": mulk, "pesinat": pesinat, "kira_tutari": kira,
            "pesinat_tarihi": pes_tarih, "baslangic": bas_tarih, "bitis": bit_tarih,
            "odeme_planı": odeme_planı
        }
        self.data["kiracilar"].append(yeni_kiraci)
        self.save_data()
    
        self.secilen_kiraci = yeni_kiraci
        self.show_odeme_plani_ekrani()
    
        self.kiraci_ad_input.text = ""
        self.pesinat_tutar_input.text = ""
        self.kira_tutar_input.text = ""
    
    def show_odeme_plani_ekrani(self):
        self.main_layout.clear_widgets()
        layout = FloatLayout()
    
        baslik = f"{self.secilen_kiraci['mulk_ad']} - {self.secilen_kiraci['ad_soyad']}"
        title = Label(text=baslik, size_hint=(0.9, 0.06), pos_hint={'x': 0.05, 'top': 0.99},
                      color=self.text_dark, bold=True, font_size='18sp', halign='center')
        layout.add_widget(title)
    
        headers = [('İzah', 0.05, 0.20), ('Tarih', 0.25, 0.20), ('Ödenen', 0.45, 0.20),
                   ('Ödenecek', 0.65, 0.20), ('Kalan', 0.85, 0.15)]
        for text, x_pos, w_hint in headers:
            lbl = Label(text=text, size_hint=(w_hint, 0.05), pos_hint={'x': x_pos, 'y': 0.85},
                        color=self.text_dark, font_size='14sp', bold=True, halign='center')
            layout.add_widget(lbl)
    
        scroll_view = ScrollView(size_hint=(0.9, 0.65), pos_hint={'x': 0.05, 'y': 0.15})
        self.odeme_detay_content = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        self.odeme_detay_content.bind(minimum_height=self.odeme_detay_content.setter('height'))
        scroll_view.add_widget(self.odeme_detay_content)
        layout.add_widget(scroll_view)
    
        self._odeme_listesini_yenile()
    
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.35, 'y': 0.02},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=lambda x: self.open_kiraci_liste(None))
        layout.add_widget(btn_geri)
    
        self.main_layout.add_widget(layout)
#8
    def open_kiraci_liste(self, instance):
        self.main_layout.clear_widgets()
        self.create_kiraci_liste_screen()
    
    def create_kiraci_liste_screen(self):
        layout = FloatLayout()
        title = Label(text='KİRACILAR', size_hint=(0.8, 0.08), pos_hint={'x': 0.1, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        scroll_view = ScrollView(size_hint=(0.9, 0.75), pos_hint={'x': 0.05, 'y': 0.15})
        self.kiraci_list_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=50)
        self.kiraci_list_layout.bind(minimum_height=self.kiraci_list_layout.setter('height'))
        scroll_view.add_widget(self.kiraci_list_layout)
        layout.add_widget(scroll_view)
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.35, 'y': 0.02},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        self.main_layout.add_widget(layout)
        self.refresh_kiraci_list()
    
    def refresh_kiraci_list(self):
        self.kiraci_list_layout.clear_widgets()
        header_row = FloatLayout(size_hint_y=None, height=50)
        header_row.add_widget(Label(text='Kiralanan', size_hint=(0.25, 1), pos_hint={'x': 0, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='left'))
        header_row.add_widget(Label(text='Kiracı', size_hint=(0.25, 1), pos_hint={'x': 0.25, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='left'))
        header_row.add_widget(Label(text='Kira Bitiş', size_hint=(0.2, 1), pos_hint={'x': 0.5, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='center'))
        header_row.add_widget(Label(text='Kira', size_hint=(0.2, 1), pos_hint={'x': 0.8, 'y': 0},
                                    color=self.accent_color, font_size='14sp', bold=True, halign='right'))
        self.kiraci_list_layout.add_widget(header_row)
    
        for kiraci in self.data.get("kiracilar", []):
            mulk_ad = kiraci.get("mulk_ad", "Bilinmiyor")
            ad_soyad = kiraci.get("ad_soyad", "Bilinmiyor")
            bitis_tarihi = kiraci.get("bitis", "01.01.25")
            kira_bedeli = kiraci.get("kira_tutari", 0)
            renk = self.kira_durumu_renk(bitis_tarihi)
            row = FloatLayout(size_hint_y=None, height=60)
            mulk_label = Label(text=mulk_ad, size_hint=(0.25, 1), pos_hint={'x': 0, 'y': 0},
                               color=renk if renk else self.text_dark, font_size='16sp', halign='left',
                               bold=True if renk else False)
            row.add_widget(mulk_label)
            ad_label = Label(text=ad_soyad, size_hint=(0.25, 1), pos_hint={'x': 0.25, 'y': 0},
                             color=renk if renk else self.text_dark, font_size='16sp', halign='left')
            row.add_widget(ad_label)
            bitis_label = Label(text=bitis_tarihi, size_hint=(0.2, 1), pos_hint={'x': 0.5, 'y': 0},
                                color=self.text_light if renk else self.text_dark, font_size='16sp', halign='center')
            if renk:
                with bitis_label.canvas.before:
                    Color(*renk)
                    bitis_label.rect = RoundedRectangle(pos=bitis_label.pos, size=bitis_label.size, radius=[20,])
                bitis_label.bind(pos=lambda inst, val: setattr(inst.rect, 'pos', val),
                                 size=lambda inst, val: setattr(inst.rect, 'size', val))
            row.add_widget(bitis_label)
            kira_label = Label(text=str(kira_bedeli), size_hint=(0.2, 1), pos_hint={'x': 0.77, 'y': 0},
                               color=self.accent_color, font_size='16sp', bold=True, halign='right')
            row.add_widget(kira_label)
            
            def on_mulk_touch(label, touch, k=kiraci):
                if label.collide_point(*touch.pos):
                    self.duzelt_kiraci_popup(k)
                    return True
                return False
            mulk_label.bind(on_touch_down=on_mulk_touch)
            self.kiraci_list_layout.add_widget(row)
#9
    def duzelt_kiraci_popup(self, kiraci):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text=f'Düzenle: {kiraci["ad_soyad"]}', halign='center', font_size='16sp'))
        
        btn_yenile = Button(text='KİRA YENİLE', size_hint_y=None, height=200, background_color=self.success)
        self.make_rounded(btn_yenile, self.success)
        btn_duzelt = Button(text='DÜZELT', size_hint_y=None, height=200, background_color=self.warning)
        self.make_rounded(btn_duzelt, self.warning)
        btn_sil = Button(text='SİL', size_hint_y=None, height=200, background_color=self.danger)
        self.make_rounded(btn_sil, self.danger)
        btn_vazgec = Button(text='VAZGEÇ', size_hint_y=None, height=200)
        self.make_rounded(btn_vazgec, self.primary)
        
        content.add_widget(btn_yenile)
        content.add_widget(btn_duzelt)
        content.add_widget(btn_sil)
        content.add_widget(btn_vazgec)
        
        popup = Popup(title='Kiracı İşlemleri', content=content, size_hint=(0.7, 0.55), auto_dismiss=False)
    
        def confirm_duzelt(instance):
            popup.dismiss()
            edit_content = BoxLayout(orientation='vertical', padding=15, spacing=10)
            edit_input = TextInput(text=kiraci["ad_soyad"], multiline=False, font_size='40sp', size_hint_y=None, height=200)
            edit_content.add_widget(Label(text='Yeni Ad Soyad:'))
            edit_content.add_widget(edit_input)
            def save_name(btn):
                new_name = edit_input.text.strip()
                if new_name:
                    kiraci["ad_soyad"] = new_name
                    self.save_data()
                    self.refresh_kiraci_list()
                edit_popup.dismiss()
            save_btn = Button(text='KAYDET', size_hint_y=None, height=200, background_color=self.success)
            self.make_rounded(save_btn, self.success)
            cancel_btn = Button(text='VAZGEÇ', size_hint_y=None, height=200)
            self.make_rounded(cancel_btn, self.primary)
            save_btn.bind(on_press=save_name)
            cancel_btn.bind(on_press=lambda x: edit_popup.dismiss())
            edit_content.add_widget(save_btn)
            edit_content.add_widget(cancel_btn)
            edit_popup = Popup(title='Adı Düzenle', content=edit_content, size_hint=(0.7, 0.4))
            edit_popup.open()
    
        def confirm_sil(instance):
            popup.dismiss()
            del_content = BoxLayout(orientation='vertical', padding=15, spacing=10)
            del_content.add_widget(Label(text=f'{kiraci["ad_soyad"]} silinsin mi?', halign='center'))
            yes_btn = Button(text='EVET, SİL', size_hint_y=None, height=200, background_color=self.danger)
            self.make_rounded(yes_btn, self.danger)
            no_btn = Button(text='HAYIR', size_hint_y=None, height=200)
            self.make_rounded(no_btn, self.primary)
            del_content.add_widget(yes_btn)
            del_content.add_widget(no_btn)
            del_popup = Popup(title='Onayla', content=del_content, size_hint=(0.7, 0.4), auto_dismiss=False)
            def delete_kiraci(btn):
                self.data["kiracilar"] = [k for k in self.data["kiracilar"] if k != kiraci]
                self.save_data()
                self.refresh_kiraci_list()
                del_popup.dismiss()
            yes_btn.bind(on_press=delete_kiraci)
            no_btn.bind(on_press=del_popup.dismiss)
            del_popup.open()
    
        def cancel(instance):
            popup.dismiss()
    
        def confirm_yenile(instance):
            popup.dismiss()
            yenile_content = BoxLayout(orientation='vertical', padding=15, spacing=10)
            mulk_ad = kiraci.get("mulk_ad", "Bilinmiyor")
            kiraci_ad = kiraci.get("ad_soyad", "Bilinmiyor")
            yenile_content.add_widget(Label(text=f'[b]{mulk_ad}[/b] - {kiraci_ad}', markup=True, font_size='18sp', color=self.accent_color))
            eski_bitis = kiraci.get("bitis", "01.01.25")
            eb_gun, eb_ay, eb_yil = map(int, eski_bitis.split('.'))
            y_bas_ay = eb_ay + 1
            y_bas_yil = eb_yil
            if y_bas_ay > 12:
                y_bas_ay = 1
                y_bas_yil += 1
            y_bit_ay = y_bas_ay
            y_bit_yil = y_bas_yil + 1
            y_bas_tarih_str = f"{eb_gun:02}.{y_bas_ay:02}.{y_bas_yil:02}"
            y_bit_tarih_str = f"{eb_gun:02}.{y_bit_ay:02}.{y_bit_yil:02}"
            yenile_content.add_widget(Label(text='Yeni Kira Başlangıç (GG.AA.YY):'))
            y_bas_input = TextInput(text=y_bas_tarih_str, multiline=False, font_size='30sp', size_hint_y=None, height=120)
            yenile_content.add_widget(y_bas_input)
            yenile_content.add_widget(Label(text='Yeni Kira Bitiş (GG.AA.YY):'))
            y_bit_input = TextInput(text=y_bit_tarih_str, multiline=False, font_size='30sp', size_hint_y=None, height=120)
            yenile_content.add_widget(y_bit_input)
            yenile_content.add_widget(Label(text='Yeni Kira Bedeli:'))
            yeni_kira_input = TextInput(text=str(kiraci.get("kira_tutari", 0)), multiline=False, input_type='number', font_size='30sp', size_hint_y=None, height=120)
            yenile_content.add_widget(yeni_kira_input)
            
            def save_yenile(btn):
                try:
                    yeni_kira = int(yeni_kira_input.text.strip())
                    y_bas = y_bas_input.text.strip()
                    y_bit = y_bit_input.text.strip()
                    if yeni_kira <= 0: raise ValueError
                    nb_gun, nb_ay, nb_yil = map(int, y_bas.split('.'))
                    nt_gun, nt_ay, nt_yil = map(int, y_bit.split('.'))
                    
                    # Mevcut kiracının kisi_id'sini al
                    eski_kisi_id = kiraci.get("kisi_id")
                    if not eski_kisi_id:
                        eski_kisi_id = f"{kiraci.get('ad_soyad')}_{kiraci.get('mulk_ad')}"
                    
                    ay_sayisi = self.ay_farki_hesapla(nb_ay, nb_yil, nt_ay, nt_yil)
                    yeni_odeme_plani = []
                    eski_plan = kiraci.get("odeme_planı", [])
                    depozito = next((item for item in eski_plan if item.get("aciklama") == "Depozito"), None)
                    if depozito:
                        yeni_odeme_plani.append(depozito)
                    curr_ay, curr_yil = nb_ay, nb_yil
                    for i in range(ay_sayisi):
                        tarih = f"{nb_gun:02}.{curr_ay:02}.{curr_yil:02}"
                        yeni_odeme_plani.append({"tip": "ana", "aciklama": f"Kira {i+1:02}", "tarih": tarih, "tutar": yeni_kira, "odenen": 0, "id": f"ana_{i+1}_{tarih}"})
                        curr_ay += 1
                        if curr_ay > 12:
                            curr_ay = 1
                            curr_yil += 1
                    
                    # Yeni kiracı kaydı oluştur (eskiyi silme)
                    yeni_kayit = {
                        "ad_soyad": kiraci_ad,
                        "mulk_ad": mulk_ad,
                        "pesinat": kiraci.get("pesinat", 0),
                        "pesinat_tarihi": kiraci.get("pesinat_tarihi", ""),
                        "kira_tutari": yeni_kira,
                        "baslangic": y_bas,
                        "bitis": y_bit,
                        "odeme_planı": yeni_odeme_plani,
                        "kisi_id": eski_kisi_id
                    }
                    
                    # ESKİ KAYDI SİLME - SADECE YENİ EKLE
                    self.data["kiracilar"].append(yeni_kayit)
                    self.save_data()
                    self.refresh_kiraci_list()
                    yenile_popup.dismiss()
                    
                    # Yeni kaydı göster
                    self.secilen_kiraci = yeni_kayit
                    self.show_odeme_plani_ekrani()
                    
                except Exception as e:
                    Popup(title='Hata', content=Label(text='Verileri kontrol edin (GG.AA.YY)!'), size_hint=(0.7, 0.3)).open()
            
            save_btn = Button(text='YENİLE VE KAYDET', size_hint_y=None, height=150, background_color=self.success)
            self.make_rounded(save_btn, self.success)
            cancel_btn = Button(text='VAZGEÇ', size_hint_y=None, height=150)
            self.make_rounded(cancel_btn, self.primary)
            save_btn.bind(on_press=save_yenile)
            cancel_btn.bind(on_press=lambda x: yenile_popup.dismiss())
            yenile_content.add_widget(save_btn)
            yenile_content.add_widget(cancel_btn)
            yenile_popup = Popup(title='Kira Yenile', content=yenile_content, size_hint=(0.9, 0.85))
            yenile_popup.open()
    
        btn_yenile.bind(on_press=confirm_yenile)
        btn_duzelt.bind(on_press=confirm_duzelt)
        btn_sil.bind(on_press=confirm_sil)
        btn_vazgec.bind(on_press=cancel)
        popup.open()
#10
    def open_kira_al(self, instance):
        self.main_layout.clear_widgets()
        self.create_kira_al_screen()
    
    def create_kira_al_screen(self):
        layout = FloatLayout()
        title = Label(text='KİRA AL', size_hint=(0.8, 0.08), pos_hint={'x': 0.1, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        scroll_view = ScrollView(size_hint=(0.9, 0.75), pos_hint={'x': 0.05, 'y': 0.15})
        self.kira_al_list_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=50)
        self.kira_al_list_layout.bind(minimum_height=self.kira_al_list_layout.setter('height'))
        scroll_view.add_widget(self.kira_al_list_layout)
        layout.add_widget(scroll_view)
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.35, 'y': 0.02},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        self.main_layout.add_widget(layout)
        self.refresh_kira_al_list()
#11
    def refresh_kira_al_list(self):
        self.kira_al_list_layout.clear_widgets()
        header_row = FloatLayout(size_hint_y=None, height=50)
        header_row.add_widget(Label(text='Kiralanan', size_hint=(0.3, 1), pos_hint={'x': 0, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='left'))
        header_row.add_widget(Label(text='Kiracı', size_hint=(0.4, 1), pos_hint={'x': 0.3, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='left'))
        header_row.add_widget(Label(text='Son Bitiş', size_hint=(0.3, 1), pos_hint={'x': 0.7, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='center'))
        self.kira_al_list_layout.add_widget(header_row)
    
        # Aynı kişi_id'ye sahip kiracıları grupla
        kisi_gruplari = {}
        for kiraci in self.data.get("kiracilar", []):
            kisi_id = kiraci.get("kisi_id")
            if not kisi_id:
                # Eski kayıtlara geçici ID ver
                kisi_id = f"{kiraci.get('ad_soyad')}_{kiraci.get('mulk_ad')}"
            
            if kisi_id not in kisi_gruplari:
                kisi_gruplari[kisi_id] = []
            kisi_gruplari[kisi_id].append(kiraci)
        
        # Her kişi için en güncel dönemi bul ve tek satır göster
        for kisi_id, kayitlar in kisi_gruplari.items():
            # Bitiş tarihine göre en güncel olanı bul
            def bitis_tarihi_anahtari(k):
                try:
                    d, m, y = map(int, k.get("bitis", "01.01.25").split('.'))
                    return y * 10000 + m * 100 + d
                except:
                    return 0
            
            en_guncel = max(kayitlar, key=bitis_tarihi_anahtari)
            mulk_ad = en_guncel.get("mulk_ad", "Bilinmiyor")
            ad_soyad = en_guncel.get("ad_soyad", "Bilinmiyor")
            bitis_tarihi = en_guncel.get("bitis", "01.01.25")
            renk = self.kira_durumu_renk(bitis_tarihi)
            
            row = FloatLayout(size_hint_y=None, height=60)
            mulk_label = Label(text=mulk_ad, size_hint=(0.3, 1), pos_hint={'x': 0, 'y': 0},
                               color=renk if renk else self.text_dark, font_size='16sp', halign='left',
                               bold=True if renk else False)
            row.add_widget(mulk_label)
            ad_label = Label(text=ad_soyad, size_hint=(0.4, 1), pos_hint={'x': 0.3, 'y': 0},
                             color=renk if renk else self.text_dark, font_size='16sp', halign='left')
            row.add_widget(ad_label)
            bitis_label = Label(text=bitis_tarihi, size_hint=(0.3, 1), pos_hint={'x': 0.7, 'y': 0},
                                color=renk if renk else self.text_dark, font_size='16sp', halign='right')
            row.add_widget(bitis_label)
            
            # Tüm kayıtları ve kisi_id'yi sakla
            def on_row_touch(label, touch, kid=kisi_id, klist=kayitlar):
                if label.collide_point(*touch.pos):
                    print(f"Tıklandı: {kid}, kayıt sayısı: {len(klist)}")  # DEBUG
                    for k in klist:
                        print(f"  - {k.get('baslangic')} -> {k.get('bitis')}, kisi_id: {k.get('kisi_id')}")
                    
                    # Tüm kayıtları tarihe göre sırala
                    def tarih_anahtari(k):
                        try:
                            d, m, y = map(int, k.get("baslangic", "01.01.25").split('.'))
                            return y * 10000 + m * 100 + d
                        except:
                            return 0
                    sirali = sorted(klist, key=tarih_anahtari)
                    
                    # Önce tüm kayıtların kisi_id'sini aynı yap
                    for k in sirali:
                        if not k.get("kisi_id"):
                            k["kisi_id"] = kid
                    
                    self.save_data()  # ID'leri kaydet
                    
                    # En son dönemi seç
                    self.secilen_kiraci = sirali[-1]
                    self.open_odeme_detay()
                    return True
                return False
            
            mulk_label.bind(on_touch_down=on_row_touch)
            ad_label.bind(on_touch_down=on_row_touch)
            bitis_label.bind(on_touch_down=on_row_touch)
            
            self.kira_al_list_layout.add_widget(row)
#12
    def open_odeme_detay(self):
        self.main_layout.clear_widgets()
        layout = FloatLayout()
        # Başlık
        baslik = f"{self.secilen_kiraci['mulk_ad']} - {self.secilen_kiraci['ad_soyad']}"
        title = Label(
            text=baslik,
            size_hint=(0.9, 0.06),
            pos_hint={'x': 0.05, 'top': 0.99},
            color=self.text_dark,
            bold=True,
            font_size='18sp',
            halign='center'
        )
        layout.add_widget(title)
    
        # --- EKRAN GÖRÜNTÜSÜ ALMA BUTONU ---
        def take_screenshot(instance):
            try:
                # 1. Klasör Hazırlığı
                app = App.get_running_app()
                b_path = getattr(self, 'backup_path', None) or getattr(app, 'backup_path', None)
                if not b_path:
                    Popup(title='Hata', content=Label(text='Önce YEDEK KLASÖRÜ seçin!'), size_hint=(0.7, 0.3)).open()
                    return
                
                odemeler_dir = os.path.join(b_path, "ödemeler")
                os.makedirs(odemeler_dir, exist_ok=True)
                
                # 2. Dosya Adı
                kiraci_ad = self.secilen_kiraci.get("ad_soyad", "Bilinmiyor").replace(" ", "_")
                mulk_ad = self.secilen_kiraci.get("mulk_ad", "Bilinmiyor").replace(" ", "_")
                timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = os.path.join(odemeler_dir, f"{kiraci_ad}_{mulk_ad}_{timestamp}.png")
                
                # 3. Ekran Görüntüsü Al
                old_clearcolor = Window.clearcolor
                Window.clearcolor = (1, 1, 1, 1)
                
                from kivy.uix.boxlayout import BoxLayout
                temp_layout = BoxLayout(orientation='vertical', size_hint_y=None, padding=20)
                temp_layout.width = Window.width
                with temp_layout.canvas.before:
                    Color(1, 1, 1, 1)
                    Rectangle(pos=(0, 0), size=(Window.width, 5000))
                
                # Başlık: Kiracı ve Mülk İsmi
                kiraci_ust = self.secilen_kiraci.get('ad_soyad', '').upper()
                mulk_ust = self.secilen_kiraci.get('mulk_ad', '').upper()
                
                lbl_kiraci = Label(text=kiraci_ust, color=(0.2, 0.6, 0.8, 1), bold=True, font_size='28sp', size_hint_y=None, height=100)
                temp_layout.add_widget(lbl_kiraci)
                lbl_mulk = Label(text=mulk_ust, color=(0.3, 0.3, 0.3, 1), bold=True, font_size='24sp', size_hint_y=None, height=80)
                temp_layout.add_widget(lbl_mulk)
                lbl_liste = Label(text="KİRA ÖDEME LİSTESİ", color=(0, 0, 0, 1), bold=True, font_size='22sp', size_hint_y=None, height=100)
                temp_layout.add_widget(lbl_liste)
                
                # Tablo başlıkları (headers değişkenini kullanıyor)
                header_box = FloatLayout(size_hint_y=None, height=50)
                for text, x_pos, w_hint in headers:
                    header_box.add_widget(Label(text=text, color=(0,0,0,1), bold=True, size_hint=(w_hint, 1), pos_hint={'x': x_pos, 'y': 0}))
                temp_layout.add_widget(header_box)
                
                # İçeriği geçici olarak taşı
                parent = self.odeme_detay_content.parent
                parent.remove_widget(self.odeme_detay_content)
                
                temp_layout.add_widget(self.odeme_detay_content)
                temp_layout.height = 150 + self.odeme_detay_content.height + 100
                
                temp_layout.do_layout()
                for child in temp_layout.children:
                    if hasattr(child, 'do_layout'):
                        child.do_layout()
                
                Clock.schedule_once(lambda dt: temp_layout.export_to_png(filename), 0.1)
                
                def restore_ui(dt):
                    temp_layout.remove_widget(self.odeme_detay_content)
                    parent.add_widget(self.odeme_detay_content)
                    Window.clearcolor = old_clearcolor
                    Popup(title='Başarılı', content=Label(text=f"Görüntü kaydedildi:\n{os.path.basename(filename)}"), size_hint=(0.7, 0.4)).open()
                
                Clock.schedule_once(restore_ui, 0.5)
            except Exception as e:
                Logger.error(f"SS Hatası: {e}")
                Popup(title='Hata', content=Label(text=f"Kayıt başarısız:\n{e}"), size_hint=(0.7, 0.4)).open()
    
        btn_ss = Button(
            text='📷',
            size_hint=(0.12, 0.07),
            pos_hint={'right': 0.98, 'top': 0.99},
            background_color=self.primary,
            color=self.text_light,
            font_size='24sp',
            bold=True
        )
        self.make_rounded(btn_ss, self.primary)
        btn_ss.bind(on_press=take_screenshot)
    
        # Tablo başlıkları
        headers= [
            ('İzah', 0.05, 0.20),
            ('Tarih', 0.25, 0.20),
            ('Ödenen', 0.45, 0.20),
            ('Ödenecek', 0.65, 0.20),
            ('Kalan', 0.85, 0.15)
        ]
        for text, x_pos, w_hint in headers:
            lbl = Label(
                text=text,
                size_hint=(w_hint, 0.05),
                pos_hint={'x': x_pos, 'y': 0.85},
                color=self.text_dark,
                font_size='14sp',
                bold=True,
                halign='center'
            )
            layout.add_widget(lbl)
    
        # Scroll View
        scroll_view = ScrollView(size_hint=(1, 0.68), pos_hint={'x': 0, 'y': 0.15})
        self.odeme_detay_content = BoxLayout(orientation='vertical', size_hint_y=None, spacing=7)
        self.odeme_detay_content.bind(minimum_height=self.odeme_detay_content.setter('height'))
        scroll_view.add_widget(self.odeme_detay_content)
        layout.add_widget(scroll_view)
        content = self.odeme_detay_content
    
        # Ödeme listesini doldur
        odeme_planı = self.secilen_kiraci.get("odeme_planı", [])
        toplam_odenen = 0
        toplam_odenecek = 0
        ilk_satir_gecti = False

        for satir in odeme_planı:
            if satir.get("tip") != "ana":
                continue
            aciklama = satir["aciklama"]
            tarih = satir["tarih"]
            orijinal_tutar = satir["tutar"]
            ana_odenen = satir.get("odenen", 0)
            parent_id = satir.get("id", f"ana_{aciklama}_{tarih}")
            alt_odemeler = [o for o in odeme_planı if o.get("parent") == parent_id]
            alt_toplam = sum(o.get("odenen", 0) for o in alt_odemeler)
            gercek_toplam_odenen = ana_odenen + alt_toplam
            kalan = orijinal_tutar - gercek_toplam_odenen
            ana_odenecek = orijinal_tutar - ana_odenen

            toplam_odenecek += orijinal_tutar
            toplam_odenen += gercek_toplam_odenen

            if ilk_satir_gecti:
                content.add_widget(self._ayirac_olustur())
            ilk_satir_gecti = True
            row = FloatLayout(size_hint_y=None, height=90)
            self.create_odeme_ana_satir(row, aciklama, tarih, ana_odenen, ana_odenecek, kalan, satir)
            content.add_widget(row)
    
            for alt in alt_odemeler:
                row_alt = FloatLayout(size_hint_y=None, height=70)
                self.create_odeme_alt_satir(row_alt, alt["tarih"], alt["odenen"], kalan, alt)
                content.add_widget(row_alt)
    
        # Toplam satırı
        toplam_kalan = toplam_odenecek - toplam_odenen
        if ilk_satir_gecti:
            content.add_widget(self._ayirac_olustur())
        toplam_row = FloatLayout(size_hint_y=None, height=70)
        toplam_label = Label(text="TOPLAM", size_hint=(0.20, 1), pos_hint={'x': 0.05, 'y': 0}, color=self.text_dark, font_size='16sp', bold=True, halign='left')
        toplam_row.add_widget(toplam_label)
    
        odenen_toplam = Label(text=str(int(toplam_odenen)), size_hint=(0.20, 1), pos_hint={'x': 0.43, 'y': 0}, color=self.success, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(odenen_toplam)
    
        odenecek_toplam = Label(text=str(int(toplam_odenecek)), size_hint=(0.20, 1), pos_hint={'x': 0.63, 'y': 0}, color=self.danger, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(odenecek_toplam)
    
        kalan_toplam = Label(text=str(int(toplam_kalan)), size_hint=(0.15, 1), pos_hint={'x': 0.84, 'y': 0}, color=self.warning, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(kalan_toplam)
        content.add_widget(toplam_row)
    
        # ÖNCEKİ / SONRAKİ / GERİ BUTONLARI
        btn_layout = FloatLayout(size_hint=(1, 0.1), pos_hint={'x': 0, 'y': 0.02})
        
        btn_onceki = Button(text='ÖNCEKİ', size_hint=(0.28, 0.8), pos_hint={'x': 0.05, 'y': 0.1},
                            color=self.text_light, font_size='16sp', bold=True, background_color=self.primary)
        self.make_rounded(btn_onceki, self.primary)
        
        btn_geri = Button(text='GERİ', size_hint=(0.28, 0.8), pos_hint={'x': 0.36, 'y': 0.1},
                          color=self.text_light, font_size='16sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        
        btn_sonraki = Button(text='SONRAKİ', size_hint=(0.28, 0.8), pos_hint={'x': 0.67, 'y': 0.1},
                             color=self.text_light, font_size='16sp', bold=True, background_color=self.primary)
        self.make_rounded(btn_sonraki, self.primary)
        
        def gecis_yap(yon):
            # Aynı kişi_id'ye sahip tüm kiracıları bul
            kisi_id = self.secilen_kiraci.get("kisi_id")
            if not kisi_id:
                kisi_id = f"{self.secilen_kiraci.get('ad_soyad')}_{self.secilen_kiraci.get('mulk_ad')}"
            
            ayni_kisi_kiracilari = [k for k in self.data.get("kiracilar", []) if k.get("kisi_id") == kisi_id]
            
            if len(ayni_kisi_kiracilari) <= 1:
                mesaj = "Bu kiracının başka dönem kaydı yok!"
                Popup(title='Bilgi', content=Label(text=mesaj), size_hint=(0.6, 0.3)).open()
                return
            
            def tarih_anahtari(k):
                try:
                    d, m, y = map(int, k.get("baslangic", "01.01.25").split('.'))
                    return y * 10000 + m * 100 + d
                except: return 0
            
            sirali_liste = sorted(ayni_kisi_kiracilari, key=tarih_anahtari)
            current_index = -1
            for i, k in enumerate(sirali_liste):
                if k == self.secilen_kiraci:
                    current_index = i
                    break
            
            yeni_index = current_index + yon
            if 0 <= yeni_index < len(sirali_liste):
                self.secilen_kiraci = sirali_liste[yeni_index]
                self.open_odeme_detay()
            else:
                mesaj = "İlk dönemdesiniz!" if yon == -1 else "Son dönemdesiniz!"
                Popup(title='Bilgi', content=Label(text=mesaj), size_hint=(0.6, 0.3)).open()
    
        btn_onceki.bind(on_press=lambda x: gecis_yap(-1))
        btn_sonraki.bind(on_press=lambda x: gecis_yap(1))
        btn_geri.bind(on_press=lambda x: self.open_kira_al(None))
        
        btn_layout.add_widget(btn_onceki)
        btn_layout.add_widget(btn_geri)
        btn_layout.add_widget(btn_sonraki)
        layout.add_widget(btn_layout)
        
        layout.add_widget(btn_ss)
        
        self.main_layout.add_widget(layout)

#13
    def _odeme_listesini_yenile(self):
        if not hasattr(self, 'odeme_detay_content') or self.odeme_detay_content is None:
            return
        self.odeme_detay_content.clear_widgets()
        odeme_planı = self.secilen_kiraci.get("odeme_planı", [])
        toplam_odenen = 0
        toplam_odenecek = 0
        ilk_satir_gecti = False

        for satir in odeme_planı:
            if satir.get("tip") != "ana":
                continue
            aciklama = satir["aciklama"]
            tarih = satir["tarih"]
            orijinal_tutar = satir["tutar"]
            ana_odenen = satir.get("odenen", 0)
            parent_id = satir.get("id", f"ana_{aciklama}_{tarih}")
            alt_odemeler = [o for o in odeme_planı if o.get("parent") == parent_id]
            alt_toplam = sum(o.get("odenen", 0) for o in alt_odemeler)
            gercek_toplam_odenen = ana_odenen + alt_toplam
            kalan = orijinal_tutar - gercek_toplam_odenen
            ana_odenecek = orijinal_tutar - ana_odenen

            toplam_odenecek += orijinal_tutar
            toplam_odenen += gercek_toplam_odenen

            if ilk_satir_gecti:
                self.odeme_detay_content.add_widget(self._ayirac_olustur())
            ilk_satir_gecti = True
            row = FloatLayout(size_hint_y=None, height=90)
            self.create_odeme_ana_satir(row, aciklama, tarih, ana_odenen, ana_odenecek, kalan, satir)
            self.odeme_detay_content.add_widget(row)
    
            for alt in alt_odemeler:
                row_alt = FloatLayout(size_hint_y=None, height=70)
                self.create_odeme_alt_satir(row_alt, alt["tarih"], alt["odenen"], kalan, alt)
                self.odeme_detay_content.add_widget(row_alt)
    
        toplam_kalan = toplam_odenecek - toplam_odenen
        if ilk_satir_gecti:
            self.odeme_detay_content.add_widget(self._ayirac_olustur())
        toplam_row = FloatLayout(size_hint_y=None, height=70)
        toplam_label = Label(text="TOPLAM", size_hint=(0.20, 1), pos_hint={'x': 0.05, 'y': 0},
                             color=self.text_dark, font_size='16sp', bold=True, halign='left')
        toplam_row.add_widget(toplam_label)
        odenen_toplam = Label(text=str(int(toplam_odenen)), size_hint=(0.20, 1), pos_hint={'x': 0.43, 'y': 0},
                              color=self.success, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(odenen_toplam)
        odenecek_toplam = Label(text=str(int(toplam_odenecek)), size_hint=(0.20, 1), pos_hint={'x': 0.63, 'y': 0},
                                color=self.danger, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(odenecek_toplam)
        kalan_toplam = Label(text=str(int(toplam_kalan)), size_hint=(0.15, 1), pos_hint={'x': 0.84, 'y': 0},
                             color=self.warning, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(kalan_toplam)
        self.odeme_detay_content.add_widget(toplam_row)
    
    def _ayirac_olustur(self):
        # Kira dönemleri arasına ince yatay çizgi
        sep = Widget(size_hint_y=None, height=6)
        with sep.canvas:
            Color(0.91, 0.29, 0.24, 0.35)
            sep._line = Rectangle(pos=(sep.x, sep.center_y - 1.5), size=(sep.width, 3))
        sep.bind(
            pos=lambda inst, val: setattr(inst._line, 'pos', (inst.x, inst.center_y - 1.5)),
            size=lambda inst, val: (setattr(inst._line, 'pos', (inst.x, inst.center_y - 1.5)),
                                    setattr(inst._line, 'size', (inst.width, 3)))
        )
        return sep

    def create_odeme_ana_satir(self, layout, aciklama, tarih, odenen, odenecek, kalan, satir):
        aciklama_lbl = Label(text=aciklama, size_hint=(0.20, 1), pos_hint={'x': 0.05, 'y': 0},
                             color=self.text_dark, font_size='14sp', bold=True, halign='left')
        def on_izah_touch(label, touch):
            if label.collide_point(*touch.pos):
                self.odeme_girisi_popup(satir)
                return True
            return False
        aciklama_lbl.bind(on_touch_down=on_izah_touch)
        layout.add_widget(aciklama_lbl)
    
        tarih_lbl = Label(text=tarih, size_hint=(0.20, 1), pos_hint={'x': 0.25, 'y': 0},
                          color=self.text_dark, font_size='14sp', bold=True, halign='center')
        layout.add_widget(tarih_lbl)
    
        odenen_lbl = Label(text=str(odenen), size_hint=(0.20, 1), pos_hint={'x': 0.45, 'y': 0},
                           color=self.success, font_size='14sp', bold=True, halign='center')
        layout.add_widget(odenen_lbl)
    
        odenecek_lbl = Label(text=str(odenecek), size_hint=(0.20, 1), pos_hint={'x': 0.65, 'y': 0},
                             color=self.danger, font_size='14sp', bold=True, halign='center')
        def on_odenecek_touch(label, touch):
            if label.collide_point(*touch.pos):
                self.duzelt_odeme_tutari(satir)
                return True
            return False
        odenecek_lbl.bind(on_touch_down=on_odenecek_touch)
        layout.add_widget(odenecek_lbl)
    
        kalan_lbl = Label(text=str(kalan), size_hint=(0.15, 1), pos_hint={'x': 0.85, 'y': 0},
                          color=self.warning, font_size='14sp', bold=True, halign='center')
        layout.add_widget(kalan_lbl)
    
    def create_odeme_alt_satir(self, layout, tarih, odenen, kalan, alt_satir):
        tarih_lbl = Label(text=tarih, size_hint=(0.20, 1), pos_hint={'x': 0.25, 'y': 0},
                          color=get_color_from_hex('#666666'), font_size='13sp', halign='center')
        layout.add_widget(tarih_lbl)
        
        odenen_lbl = Label(text=str(odenen), size_hint=(0.20, 1), pos_hint={'x': 0.45, 'y': 0},
                           color=self.success, font_size='13sp', halign='center')
        layout.add_widget(odenen_lbl)
        
        odenecek_lbl = Label(text="0", size_hint=(0.20, 1), pos_hint={'x': 0.65, 'y': 0},
                             color=self.danger, font_size='13sp', halign='center')
        layout.add_widget(odenecek_lbl)
        
        kalan_lbl = Label(text=str(int(kalan)), size_hint=(0.15, 1), pos_hint={'x': 0.85, 'y': 0},
                          color=self.warning, font_size='13sp', bold=True, halign='center')
        def on_kalan_touch(label, touch):
            if label.collide_point(*touch.pos):
                self.alt_satir_popup(alt_satir)
                return True
            return False
        kalan_lbl.bind(on_touch_down=on_kalan_touch)
        layout.add_widget(kalan_lbl)
#14
    def odeme_girisi_popup(self, ana_satir):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text=f"Ödeme Gir: {ana_satir['aciklama']}", font_size='16sp', bold=True))
        
        bugun = datetime.date.today()
        gun_spinner = Spinner(text=f"{bugun.day:02}", values=[f"{i:02}" for i in range(1,32)], size_hint_y=None, height=50)
        self.make_rounded(gun_spinner, self.secondary)
        ay_spinner = Spinner(text=f"{bugun.month:02}", values=[f"{i:02}" for i in range(1,13)], size_hint_y=None, height=50)
        self.make_rounded(ay_spinner, self.secondary)
        yil_spinner = Spinner(text=f"{bugun.year % 100:02}", values=[f"{i:02}" for i in range(24,35)], size_hint_y=None, height=50)
        self.make_rounded(yil_spinner, self.secondary)
        
        tarih_layout = BoxLayout(spacing=5)
        tarih_layout.add_widget(gun_spinner)
        tarih_layout.add_widget(ay_spinner)
        tarih_layout.add_widget(yil_spinner)
        content.add_widget(Label(text="Tarih (Gün/Ay/Yıl):"))
        content.add_widget(tarih_layout)
        
        tutar_input = TextInput(hint_text="Ödenen Tutar", input_type='number', font_size='40sp', multiline=False, size_hint_y=None, height=200)
        content.add_widget(tutar_input)
        
        btn_kaydet = Button(text="KAYDET", size_hint_y=None, height=200, background_color=self.success)
        self.make_rounded(btn_kaydet, self.success)
        btn_iptal = Button(text="VAZGEÇ", size_hint_y=None, height=200, background_color=self.danger)
        self.make_rounded(btn_iptal, self.danger)
        content.add_widget(btn_kaydet)
        content.add_widget(btn_iptal)
        
        popup = Popup(title="Yeni Ödeme", content=content, size_hint=(0.8, 0.6))
        
        def kaydet(instance):
            try:
                tutar = int(tutar_input.text or 0)
                if tutar <= 0:
                    raise ValueError("Tutar 0'dan büyük olmalı")
                tarih = f"{gun_spinner.text}.{ay_spinner.text}.{yil_spinner.text}"
                yeni_odeme = {
                    "id": datetime.datetime.now().strftime("%Y%m%d%H%M%S%f"),
                    "parent": ana_satir.get("id", f"ana_{ana_satir['aciklama']}_{ana_satir['tarih']}"),
                    "tarih": tarih,
                    "odenen": tutar,
                    "tip": "alt"
                }
                self.secilen_kiraci["odeme_planı"].append(yeni_odeme)
                self.save_data()
                popup.dismiss()
                self.open_odeme_detay()
            except Exception as e:
                Popup(title="Hata", content=Label(text=str(e)), size_hint=(0.6, 0.3)).open()
        
        btn_kaydet.bind(on_press=kaydet)
        btn_iptal.bind(on_press=popup.dismiss)
        popup.open()

    def alt_satir_popup(self, alt_satir):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text="İşlem Seçin", font_size='16sp'))
        btn_duzelt = Button(text="DÜZELT", size_hint_y=None, height=200, background_color=self.warning)
        self.make_rounded(btn_duzelt, self.warning)
        btn_sil = Button(text="SİL", size_hint_y=None, height=200, background_color=self.danger)
        self.make_rounded(btn_sil, self.danger)
        btn_vazgec = Button(text="VAZGEÇ", size_hint_y=None, height=200)
        self.make_rounded(btn_vazgec, self.primary)
        content.add_widget(btn_duzelt)
        content.add_widget(btn_sil)
        content.add_widget(btn_vazgec)
        popup = Popup(title="Ödeme İşlemi", content=content, size_hint=(0.7, 0.5))
    
        def sil(instance):
            silinen_tutar = alt_satir["odenen"]
            parent_id = alt_satir.get("parent")
            for satir in self.secilen_kiraci["odeme_planı"]:
                if satir.get("id") == parent_id:
                    satir["odenen"] = max(0, satir.get("odenen", 0) - silinen_tutar)
                    break
            self.secilen_kiraci["odeme_planı"] = [
                o for o in self.secilen_kiraci["odeme_planı"] if o.get("id") != alt_satir.get("id")
            ]
            self.save_data()
            popup.dismiss()
            self.open_odeme_detay()   
    
        def duzelt(instance):
            popup.dismiss()
            content2 = BoxLayout(orientation='vertical', padding=15, spacing=10)
            tutar_input = TextInput(text=str(alt_satir["odenen"]), input_type='number', font_size='40sp', multiline=False, size_hint_y=None, height=200)
            content2.add_widget(Label(text="Yeni Tutar:"))
            content2.add_widget(tutar_input)
            btn_kaydet2 = Button(text="KAYDET", size_hint_y=None, height=200, background_color=self.success)
            self.make_rounded(btn_kaydet2, self.success)
            btn_iptal2 = Button(text="VAZGEÇ", size_hint_y=None, height=200, background_color=self.danger)
            self.make_rounded(btn_iptal2, self.danger)
            content2.add_widget(btn_kaydet2)
            content2.add_widget(btn_iptal2)
            popup2 = Popup(title="Tutar Düzenle", content=content2, size_hint=(0.6, 0.4))
            
            def kaydet2(inst):
                try:
                    yeni_tutar = int(tutar_input.text or 0)
                    if yeni_tutar < 0:
                        raise ValueError
                    alt_satir["odenen"] = yeni_tutar
                    self.save_data()
                    popup2.dismiss()
                    self.open_odeme_detay()
                except:
                    Popup(title="Hata", content=Label(text="Geçersiz tutar"), size_hint=(0.6, 0.3)).open()
            
            btn_kaydet2.bind(on_press=kaydet2)
            btn_iptal2.bind(on_press=popup2.dismiss)
            popup2.open()
        
        btn_duzelt.bind(on_press=duzelt)
        btn_sil.bind(on_press=sil)
        btn_vazgec.bind(on_press=popup.dismiss)
        popup.open()

    def duzelt_odeme_tutari(self, ana_satir):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text=f"Tutarı Düzenle: {ana_satir['aciklama']}", font_size='16sp'))
        tutar_input = TextInput(text=str(ana_satir["tutar"]), input_type='number', font_size='40sp', multiline=False, size_hint_y=None, height=200)
        content.add_widget(Label(text="Yeni Tutar:"))
        content.add_widget(tutar_input)
        btn_kaydet = Button(text="KAYDET", size_hint_y=None, height=180, background_color=self.success)
        self.make_rounded(btn_kaydet, self.success)
        btn_vazgec = Button(text="VAZGEÇ", size_hint_y=None, height=180, background_color=self.danger)
        self.make_rounded(btn_vazgec, self.danger)
        content.add_widget(btn_kaydet)
        content.add_widget(btn_vazgec)
        popup = Popup(title="Ana Tutar Düzenle", content=content, size_hint=(0.6, 0.4))
        
        def kaydet(instance):
            try:
                yeni_tutar = int(tutar_input.text or 0)
                if yeni_tutar < 0:
                    raise ValueError
                ana_satir["tutar"] = yeni_tutar
                self.save_data()
                popup.dismiss()
                self.open_odeme_detay()
            except:
                Popup(title="Hata", content=Label(text="Geçersiz tutar"), size_hint=(0.6, 0.3)).open()
        
        btn_kaydet.bind(on_press=kaydet)
        btn_vazgec.bind(on_press=popup.dismiss)
        popup.open()
#15
    def open_yedek(self, instance):
        self.main_layout.clear_widgets()
        self.create_yedek_screen()
    
    def create_yedek_screen(self):
        layout = FloatLayout()
        title = Label(text='YEDEK AYARLARI', size_hint=(0.8, 0.08), pos_hint={'x': 0.1, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        
        path_text = self.backup_path if self.backup_path else 'Seçilmedi'
        self.path_label = Label(text=f"Yol: {path_text}", size_hint=(0.9, 0.05), pos_hint={'x': 0.05, 'top': 0.93},
                                color=self.accent_color, font_size='14sp', halign='center', italic=True)
        layout.add_widget(self.path_label)
        
        layout.add_widget(Label(text="Otomatik Yedekleme:", size_hint=(0.4, 0.05), pos_hint={'x': 0.1, 'y': 0.85},
                                color=self.text_dark, halign='left'))
        self.auto_switch = Switch(active=self.auto_backup, size_hint=(0.2, 0.05), pos_hint={'x': 0.6, 'y': 0.85})
        self.auto_switch.bind(active=self.on_auto_backup_change)
        layout.add_widget(self.auto_switch)
    
        layout.add_widget(Label(text="Yedekleme Sıklığı (Gün):", size_hint=(0.4, 0.05), pos_hint={'x': 0.1, 'y': 0.78},
                                color=self.text_dark, halign='left'))
        self.freq_spinner = Spinner(text=str(self.backup_interval), values=('1', '3', '7', '15', '30'),
                                    size_hint=(0.2, 0.05), pos_hint={'x': 0.6, 'y': 0.78})
        self.make_rounded(self.freq_spinner, self.secondary)
        self.freq_spinner.bind(text=self.on_interval_change)
        layout.add_widget(self.freq_spinner)
    
        btn_klasor = Button(text='YEDEK\nKLASÖRÜ', size_hint=(0.35, 0.12), pos_hint={'x': 0.1, 'y': 0.60},
                            color=self.text_light, font_size='16sp', bold=True, halign='center', background_color=self.primary)
        self.make_rounded(btn_klasor, self.primary)
        btn_klasor.bind(on_press=self.set_backup_path)
        layout.add_widget(btn_klasor)
        
        btn_yedekle = Button(text='YEDEKLE', size_hint=(0.35, 0.12), pos_hint={'x': 0.6, 'y': 0.60},
                             color=self.text_light, font_size='16sp', bold=True, background_color=self.success)
        self.make_rounded(btn_yedekle, self.success)
        btn_yedekle.bind(on_press=self.yedekle)
        layout.add_widget(btn_yedekle)
        
        btn_geri_yukle = Button(text='YEDEKTEN\nDÖN', size_hint=(0.35, 0.12), pos_hint={'x': 0.35, 'y': 0.42},
                                color=self.text_light, font_size='16sp', bold=True, halign='center', background_color=self.warning)
        self.make_rounded(btn_geri_yukle, self.warning)
        btn_geri_yukle.bind(on_press=self.restore_from_backup)
        layout.add_widget(btn_geri_yukle)
        
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.35, 'y': 0.02},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        
        self.main_layout.add_widget(layout)
    
    def set_backup_path(self, instance):
        try:
            popup = KlasorSecimPopup(self.set_backup_path_callback, app=self)
            popup.open()
        except Exception as e:
            Logger.error(f'Klasör seçim popup hatası: {e}')
            Popup(title='Hata', content=Label(text=f'Klasör seçimi başarısız:\n{e}'), size_hint=(0.7, 0.4)).open()
    
    def set_backup_path_callback(self, path):
        try:
            if not path or path.strip() == '':
                raise ValueError('Geçerli bir klasör yolu seçilmedi!')
            self.backup_path = path
            os.makedirs(path, exist_ok=True)
            Logger.info(f'Yedek klasörü ayarlandı: {path}')
            if hasattr(self, 'path_label'):
                self.path_label.text = f"Yol: {path}"
            self.save_data()
            Popup(title='Başarılı', content=Label(text=f"Yedek klasörü ayarlandı:\n{path}"), size_hint=(0.7, 0.4)).open()
        except Exception as e:
            Logger.error(f'Yedek klasörü ayarlama hatası: {e}')
            Popup(title='Hata', content=Label(text=f'Klasör oluşturma başarısız:\n{e}'), size_hint=(0.7, 0.4)).open()
    
    def yedekle(self, instance, auto=False):
        b_path = self.backup_path
        if not b_path:
            if not auto:
                Popup(title='Hata', content=Label(text='Önce YEDEK KLASÖRÜ seçin!'), size_hint=(0.7, 0.3)).open()
            return
        try:
            if not os.path.exists(self.data_file):
                raise FileNotFoundError(f'Veri dosyası bulunamadı: {self.data_file}')
            if not os.path.exists(b_path):
                os.makedirs(b_path, exist_ok=True)
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = os.path.join(b_path, f"backup_{timestamp}.json")
            shutil.copy(self.data_file, backup_file)
            if not auto:
                Popup(title='Başarılı', content=Label(text=f"Yedek alındı:\n{os.path.basename(backup_file)}"), size_hint=(0.7, 0.4)).open()
        except Exception as e:
            Logger.error(f'Yedekleme hatası: {e}')
            if not auto:
                Popup(title='Hata', content=Label(text=f"Yedekleme başarısız:\n{e}"), size_hint=(0.7, 0.4)).open()
    
    def restore_from_backup(self, instance, auto=False):
        b_path = self.backup_path
        if not b_path:
            if not auto:
                Popup(title='Hata', content=Label(text='Önce YEDEK KLASÖRÜ seçin!'), size_hint=(0.7, 0.3)).open()
            return
        try:
            if not os.path.exists(b_path):
                raise FileNotFoundError(f'Yedek klasörü bulunamadı: {b_path}')
            backups = glob.glob(os.path.join(b_path, "backup_*.json"))
            if not backups:
                raise FileNotFoundError(f"Yedek dosyası bulunamadı!\nKlasör: {b_path}")
            latest = max(backups, key=os.path.getctime)
            if os.path.exists(self.data_file):
                shutil.copy(self.data_file, self.data_file + '.before_restore')
            shutil.copy(latest, self.data_file)
            self.load_data()
            self.auto_backup = self.data.get('auto_backup', False)
            self.backup_interval = self.data.get('backup_interval', 1)
            self.last_backup_date = self.data.get('last_backup_date', '')
            self.backup_path = self.data.get('backup_path', '')
            if not auto:
                Popup(title='Başarılı', content=Label(text=f"Geri yükleme tamamlandı:\n{os.path.basename(latest)}"), size_hint=(0.7, 0.4)).open()
            self.go_back(None)
        except Exception as e:
            Logger.error(f'Geri yükleme hatası: {e}')
            if not auto:
                Popup(title='Hata', content=Label(text=f"Geri yükleme başarısız:\n{e}"), size_hint=(0.7, 0.4)).open()
    
    def check_auto_backup(self, dt):
        if not self.auto_backup or not self.backup_path:
            return
        today = datetime.date.today()
        try:
            if self.last_backup_date:
                last_date = datetime.datetime.strptime(self.last_backup_date, '%Y-%m-%d').date()
                if (today - last_date).days >= self.backup_interval:
                    self.yedekle(None, auto=True)
                    self.last_backup_date = today.strftime('%Y-%m-%d')
                    self.save_data()
            else:
                self.yedekle(None, auto=True)
                self.last_backup_date = today.strftime('%Y-%m-%d')
                self.save_data()
        except Exception as e:
            Logger.error(f"Otomatik yedekleme kontrol hatası: {e}")
    
    def on_auto_backup_change(self, switch, value):
        self.auto_backup = value
        self.save_data()
    
    def on_interval_change(self, spinner, text):
        self.backup_interval = int(text)
        self.save_data()
#16
class KlasorSecimPopup(Popup):
    def __init__(self, callback, app=None, **kwargs):
        super().__init__(**kwargs)
        self.callback = callback
        self.app = app
        self.title = 'Yedek Klasörü Seçin'
        self.size_hint = (0.9, 0.9)
        layout = BoxLayout(orientation='vertical')
        self.file_chooser = FileChooserListView(
            path=get_external_storage_path(),
            dirselect=True,
            filters=[]
        )
        layout.add_widget(self.file_chooser)
        button_layout = BoxLayout(size_hint_y=None, height=100)
        btn_iptal = Button(text='İptal')
        btn_sec = Button(text='Seç')
        
        if app:
            app.make_rounded(btn_iptal, app.primary)
            app.make_rounded(btn_sec, app.primary)
        
        btn_iptal.bind(on_press=self.dismiss)
        btn_sec.bind(on_press=self.select_folder)
        button_layout.add_widget(btn_iptal)
        button_layout.add_widget(btn_sec)
        layout.add_widget(button_layout)
        self.content = layout

    def select_folder(self, instance):
        try:
            if self.file_chooser.selection:
                selected_path = self.file_chooser.selection[0]
                if os.path.isdir(selected_path):
                    self.callback(selected_path)
                else:
                    self.callback(os.path.dirname(selected_path))
            else:
                self.callback(self.file_chooser.path)
            self.dismiss()
        except Exception as e:
            Logger.error(f'Klasör seçim hatası: {e}')
            Popup(title='Hata', content=Label(text=f'Klasör seçimi başarısız:\n{e}'), size_hint=(0.7, 0.4)).open()


if __name__ == '__main__':
    ZDKiraApp().run()