import sys
import json
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QTabWidget, QLabel, QLineEdit, 
                             QPushButton, QTableWidget, QTableWidgetItem, 
                             QMessageBox, QDoubleSpinBox, QSpinBox, QFormLayout, 
                             QHeaderView, QComboBox, QFrame, QDialog)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

DATA_FILE = "depo_verisi.json"

# =================================================================
# 1. VERİ VE İŞ MANTIĞI
# =================================================================

class VeriYonetimi:
    @staticmethod
    def kaydet(envanter):
        data = {u_id: {"ad": u.ad, "stok": u.stok, "fiyat": u.fiyat} 
                for u_id, u in envanter.items()}
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    @staticmethod
    def yukle():
        if not os.path.exists(DATA_FILE): return {}
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {u_id: Urun(u_id, d['ad'], d['stok'], d['fiyat']) 
                        for u_id, d in data.items()}
        except: return {}

class Urun:
    def __init__(self, urun_id, ad, stok, fiyat):
        self.urun_id = urun_id
        self.ad = ad
        self.stok = stok
        self.fiyat = fiyat

# =================================================================
# 2. GİRİŞ EKRANI
# =================================================================

class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sistem Yetkilendirme")
        self.setFixedSize(350, 250)
        self.setStyleSheet("QDialog { background-color: #1a1a1a; } QLabel { color: white; } "
                           "QLineEdit { padding: 10px; background: #2b2b2b; color: white; border-radius: 4px; } "
                           "QPushButton { background: #0078d4; color: white; padding: 10px; font-weight: bold; }")
        
        layout = QVBoxLayout()
        layout.addWidget(QLabel("YÖNETİCİ GİRİŞİ"))
        self.user = QLineEdit(); self.user.setPlaceholderText("Kullanıcı Adı")
        self.password = QLineEdit(); self.password.setPlaceholderText("Şifre"); self.password.setEchoMode(QLineEdit.Password)
        btn = QPushButton("OTURUM AÇ")
        btn.clicked.connect(self.check)
        layout.addWidget(self.user); layout.addWidget(self.password); layout.addWidget(btn)
        self.setLayout(layout)

    def check(self):
        if self.user.text() == "admin" and self.password.text() == "1234":
            self.accept()
        else:
            QMessageBox.critical(self, "Hata", "Yetkisiz Erişim!")

# =================================================================
# 3. ANA PANEL
# =================================================================

class DepoYonetimSistemi(QMainWindow):
    def __init__(self):
        super().__init__()
        self.envanter = VeriYonetimi.yukle()
        self.setWindowTitle("Nizamiyet Depo Pro v4.0")
        self.resize(1100, 800)
        
        self.setStyleSheet("""
            QMainWindow { background-color: #f3f3f3; }
            QTabWidget::pane { border: 1px solid #ccc; background: white; }
            QTabBar::tab { padding: 15px 30px; background: #e1e1e1; }
            QTabBar::tab:selected { background: white; border-bottom: 3px solid #28a745; font-weight: bold; }
            QPushButton#actionBtn { background: #28a745; color: white; font-weight: bold; border-radius: 4px; padding: 12px; }
            QPushButton#sellBtn { background: #e67e22; color: white; font-weight: bold; border-radius: 4px; padding: 12px; }
            QTableWidget { border: none; }
        """)

        self.merkez = QWidget()
        self.setCentralWidget(self.merkez)
        layout = QVBoxLayout(self.merkez)
        self.sekmeler = QTabWidget()
        layout.addWidget(self.sekmeler)
        
        self.arayuz_hazirla()
        self.tabloyu_yenile()

    def arayuz_hazirla(self):
        # --- SEKME 1: DEPO DURUMU ---
        self.tab_env = QWidget()
        env_lay = QVBoxLayout(self.tab_env)
        
        btn_bar = QHBoxLayout()
        btn_save = QPushButton("💾 Değişiklikleri Kaydet")
        btn_save.clicked.connect(self.manuel_kaydet)
        btn_bar.addWidget(btn_save); btn_bar.addStretch()
        
        self.tablo = QTableWidget(0, 4)
        self.tablo.setHorizontalHeaderLabels(["ID", "Ürün Adı", "Stok", "Fiyat (₺)"])
        self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        env_lay.addLayout(btn_bar)
        env_lay.addWidget(self.tablo)
        self.sekmeler.addTab(self.tab_env, "📦 Depo Durumu")

        # --- SEKME 2: SATIŞ PANELİ (YENİ) ---
        self.tab_sell = QWidget()
        sell_lay = QVBoxLayout(self.tab_sell)
        
        sell_form_frame = QFrame()
        sell_form_frame.setFixedWidth(500)
        sell_form = QFormLayout(sell_form_frame)
        sell_form.setSpacing(20)
        
        self.combo_satis_urun = QComboBox()
        self.in_satis_adet = QSpinBox(); self.in_satis_adet.setRange(1, 1000)
        btn_onay_satis = QPushButton("SATIŞI GERÇEKLEŞTİR")
        btn_onay_satis.setObjectName("sellBtn")
        btn_onay_satis.clicked.connect(self.satis_islem)
        
        sell_form.addRow(QLabel("<h2>Hızlı Satış</h2>"))
        sell_form.addRow("Ürün Seçin:", self.combo_satis_urun)
        sell_form.addRow("Satış Adedi:", self.in_satis_adet)
        sell_form.addRow(btn_onay_satis)
        
        sell_lay.addStretch()
        sell_lay.addWidget(sell_form_frame, alignment=Qt.AlignCenter)
        sell_lay.addStretch()
        
        # Satış Geçmişi Basit Liste
        self.txt_gecmis = QTableWidget(0, 3)
        self.txt_gecmis.setHorizontalHeaderLabels(["Ürün", "Adet", "Toplam Tutar"])
        self.txt_gecmis.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.txt_gecmis.setFixedHeight(200)
        sell_lay.addWidget(QLabel("<b>Son Yapılan Satışlar:</b>"))
        sell_lay.addWidget(self.txt_gecmis)
        
        self.sekmeler.addTab(self.tab_sell, "🛒 Satış Yap")

        # --- SEKME 3: YENİ ÜRÜN EKLE ---
        self.tab_add = QWidget()
        f_lay = QFormLayout(self.tab_add)
        f_lay.setContentsMargins(100, 50, 100, 50)
        self.in_id = QLineEdit(); self.in_ad = QLineEdit()
        self.in_stok = QSpinBox(); self.in_stok.setRange(0, 99999)
        self.in_fiyat = QDoubleSpinBox(); self.in_fiyat.setRange(0, 999999)
        btn_add = QPushButton("ENVANTERE KAYDET")
        btn_add.setObjectName("actionBtn")
        btn_add.clicked.connect(self.urun_ekle)
        f_lay.addRow("ID:", self.in_id); f_lay.addRow("Ad:", self.in_ad)
        f_lay.addRow("Stok:", self.in_stok); f_lay.addRow("Fiyat:", self.in_fiyat)
        f_lay.addRow(btn_add)
        self.sekmeler.addTab(self.tab_add, "➕ Ürün Ekle")

    def urun_ekle(self):
        u_id = self.in_id.text().strip().upper()
        if not u_id or not self.in_ad.text(): return
        self.envanter[u_id] = Urun(u_id, self.in_ad.text(), self.in_stok.value(), self.in_fiyat.value())
        VeriYonetimi.kaydet(self.envanter)
        self.tabloyu_yenile()
        QMessageBox.information(self, "Bilgi", "Ürün eklendi.")

    def satis_islem(self):
        u_id = self.combo_satis_urun.currentData()
        if not u_id: return
        
        urun = self.envanter[u_id]
        adet = self.in_satis_adet.value()
        
        if urun.stok >= adet:
            urun.stok -= adet
            toplam = urun.fiyat * adet
            
            # Kaydet ve Yenile
            VeriYonetimi.kaydet(self.envanter)
            self.tabloyu_yenile()
            
            # Satış Geçmişine Ekle
            row = self.txt_gecmis.rowCount()
            self.txt_gecmis.insertRow(row)
            self.txt_gecmis.setItem(row, 0, QTableWidgetItem(urun.ad))
            self.txt_gecmis.setItem(row, 1, QTableWidgetItem(str(adet)))
            self.txt_gecmis.setItem(row, 2, QTableWidgetItem(f"{toplam:,.2f} ₺"))
            
            QMessageBox.information(self, "Satış Başarılı", f"{adet} adet {urun.ad} satıldı.\nToplam Tutar: {toplam:,.2f} ₺")
        else:
            QMessageBox.warning(self, "Yetersiz Stok", f"Depoda sadece {urun.stok} adet var!")

    def manuel_kaydet(self):
        for r in range(self.tablo.rowCount()):
            u_id = self.tablo.item(r, 0).text()
            self.envanter[u_id].ad = self.tablo.item(r, 1).text()
            self.envanter[u_id].stok = int(self.tablo.item(r, 2).text())
            self.envanter[u_id].fiyat = float(self.tablo.item(r, 3).text())
        VeriYonetimi.kaydet(self.envanter)
        self.tabloyu_yenile()
        QMessageBox.information(self, "Başarılı", "Veriler güncellendi.")

    def tabloyu_yenile(self):
        self.tablo.setRowCount(0)
        self.combo_satis_urun.clear()
        for u_id, urun in self.envanter.items():
            row = self.tablo.rowCount()
            self.tablo.insertRow(row)
            it_id = QTableWidgetItem(u_id); it_id.setFlags(it_id.flags() ^ Qt.ItemIsEditable)
            self.tablo.setItem(row, 0, it_id)
            self.tablo.setItem(row, 1, QTableWidgetItem(urun.ad))
            self.tablo.setItem(row, 2, QTableWidgetItem(str(urun.stok)))
            self.tablo.setItem(row, 3, QTableWidgetItem(str(urun.fiyat)))
            
            # Satış menüsündeki listeyi güncelle
            self.combo_satis_urun.addItem(f"{urun.ad} (Kalan: {urun.stok})", u_id)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    login = LoginDialog()
    if login.exec_() == QDialog.Accepted:
        pencere = DepoYonetimSistemi()
        pencere.show()
        sys.exit(app.exec_())