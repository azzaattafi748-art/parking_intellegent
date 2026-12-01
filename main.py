import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import sqlite3, threading, re

try:
    import cv2
    from PIL import Image, ImageTk
except ImportError:
    cv2 = None
    Image = ImageTk = None

DB_NAME = 'parking.db'

class ParkingApp:
    def __init__(self, root):
        self.root = root
        self.root.title('Parking Intelligent - Reconnaissance des plaques')
        self.root.geometry('1100x720')
        self.root.configure(bg='#edf2f7')
        self.cap = None
        self.running = False
        self.camera_frame = None
        self.last_plate = ''
        self.mode = tk.StringVar(value='Entrée')
        self.init_db()
        self.setup_ui()
        self.refresh_table()
        self.root.protocol('WM_DELETE_WINDOW', self.close)

    def init_db(self):
        with sqlite3.connect(DB_NAME) as con:
            con.execute('''CREATE TABLE IF NOT EXISTS parking_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plate TEXT NOT NULL,
                entry_time TEXT NOT NULL,
                exit_time TEXT,
                duration_minutes INTEGER
            )''')

    def setup_ui(self):
        header = tk.Frame(self.root, bg='#17365d', height=70)
        header.pack(fill='x')
        tk.Label(header, text='PARKING INTELLIGENT', fg='white', bg='#17365d',
                 font=('Arial', 22, 'bold')).pack(pady=15)

        main = tk.Frame(self.root, bg='#edf2f7')
        main.pack(fill='both', expand=True, padx=18, pady=15)
        left = tk.Frame(main, bg='#edf2f7')
        left.pack(side='left', fill='y', padx=(0, 15))
        right = tk.Frame(main, bg='white', bd=1, relief='solid')
        right.pack(side='right', fill='both', expand=True)

        self.video_label = tk.Label(left, text='Caméra arrêtée', bg='#202a35', fg='white',
                                   width=55, height=18, font=('Arial', 12))
        self.video_label.pack(pady=(0, 12))
        ttk.Button(left, text='Démarrer la caméra', command=self.start_camera).pack(fill='x', pady=4)
        ttk.Button(left, text='Arrêter la caméra', command=self.stop_camera).pack(fill='x', pady=4)

        tk.Label(left, text='Mode de pointage', bg='#edf2f7', font=('Arial', 12, 'bold')).pack(pady=(18, 5))
        ttk.Combobox(left, textvariable=self.mode, values=['Entrée', 'Sortie'], state='readonly').pack(fill='x')
        tk.Label(left, text='Plaque détectée / saisie manuelle', bg='#edf2f7').pack(pady=(15, 5))
        self.plate_entry = ttk.Entry(left, font=('Arial', 16), justify='center')
        self.plate_entry.pack(fill='x', pady=4)
        ttk.Button(left, text='Valider le pointage', command=self.process_plate).pack(fill='x', pady=4)
        ttk.Button(left, text='Actualiser la liste', command=self.refresh_table).pack(fill='x', pady=4)
        self.status = tk.Label(left, text='Prêt', bg='#edf2f7', fg='#17365d', wraplength=350)
        self.status.pack(pady=15)

        tk.Label(right, text='Historique du parking', bg='white', font=('Arial', 16, 'bold')).pack(pady=10)
        columns = ('plate', 'entry', 'exit', 'duration', 'state')
        self.tree = ttk.Treeview(right, columns=columns, show='headings', height=20)
        headings = {'plate':'Plaque', 'entry':'Entrée', 'exit':'Sortie', 'duration':'Durée (min)', 'state':'État'}
        widths = {'plate':150, 'entry':190, 'exit':190, 'duration':100, 'state':100}
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor='center')
        self.tree.pack(fill='both', expand=True, padx=10, pady=10)
        ttk.Button(right, text='Supprimer l’enregistrement sélectionné', command=self.delete_record).pack(pady=10)

    def start_camera(self):
        if cv2 is None:
            messagebox.showerror('Bibliothèques manquantes', 'Installez OpenCV et Pillow avec pip.')
            return
        if self.running:
            return
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            messagebox.showerror('Caméra', 'Impossible d’ouvrir la caméra. Vérifiez son branchement.')
            self.cap = None
            return
        self.running = True
        self.status.config(text='Caméra active. Placez un véhicule dans le champ.')
        self.update_camera()

    def stop_camera(self):
        self.running = False
        if self.cap:
            self.cap.release()
            self.cap = None
        self.video_label.config(image='', text='Caméra arrêtée')

    def update_camera(self):
        if not self.running or not self.cap:
            return
        ret, frame = self.cap.read()
        if ret:
            self.camera_frame = frame.copy()
            display = frame.copy()
            # Détection de véhicules (cascade OpenCV, selon installation/version)
            try:
                cascade_path = cv2.data.haarcascades + 'haarcascade_car.xml'
                car_cascade = cv2.CascadeClassifier(cascade_path)
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                if not car_cascade.empty():
                    cars = car_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3, minSize=(60, 60))
                    for (x, y, w, h) in cars:
                        cv2.rectangle(display, (x, y), (x+w, y+h), (0, 255, 0), 2)
                        cv2.putText(display, 'Vehicule', (x, max(20, y-8)), cv2.FONT_HERSHEY_SIMPLEX,
                                    0.6, (0,255,0), 2)
            except Exception:
                pass
            rgb = cv2.cvtColor(display, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb)
            img.thumbnail((640, 360))
            photo = ImageTk.PhotoImage(img)
            self.video_label.config(image=photo, text='')
            self.video_label.image = photo
        self.root.after(30, self.update_camera)

    def normalize_plate(self, text):
        text = text.upper().replace(' ', '').replace('-', '')
        return re.sub(r'[^A-Z0-9]', '', text)

    def read_plate(self):
        if self.camera_frame is None:
            return ''
        frame = self.camera_frame.copy()
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
        gray = cv2.GaussianBlur(gray, (3, 3), 0)
        # EasyOCR optionnel : recherche sur image entière; pour prototype, l'utilisateur peut corriger.
        try:
            import easyocr
            reader = easyocr.Reader(['en'], gpu=False)
            results = reader.readtext(gray)
            candidates = [self.normalize_plate(r[1]) for r in results if r[2] > 0.25]
            candidates = [s for s in candidates if len(s) >= 4]
            if candidates:
                return max(candidates, key=len)
        except Exception:
            pass
        return ''

    def process_plate(self):
        plate = self.normalize_plate(self.plate_entry.get())
        if not plate:
            plate = self.read_plate()
            if plate:
                self.plate_entry.delete(0, tk.END)
                self.plate_entry.insert(0, plate)
        if not plate:
            messagebox.showwarning('Plaque non lue', 'OCR indisponible ou plaque non reconnue. Saisissez la plaque manuellement.')
            return
        now = datetime.now()
        stamp = now.strftime('%Y-%m-%d %H:%M:%S')
        with sqlite3.connect(DB_NAME) as con:
            if self.mode.get() == 'Entrée':
                active = con.execute('SELECT id FROM parking_records WHERE plate=? AND exit_time IS NULL', (plate,)).fetchone()
                if active:
                    messagebox.showwarning('Pointage', f'{plate} est déjà dans le parking.')
                    return
                con.execute('INSERT INTO parking_records (plate, entry_time) VALUES (?,?)', (plate, stamp))
                self.status.config(text=f'Entrée enregistrée : {plate} - {stamp}')
            else:
                row = con.execute('SELECT id, entry_time FROM parking_records WHERE plate=? AND exit_time IS NULL ORDER BY id DESC LIMIT 1', (plate,)).fetchone()
                if not row:
                    messagebox.showwarning('Pointage', f'Aucune entrée active trouvée pour {plate}.')
                    return
                entry_dt = datetime.strptime(row[1], '%Y-%m-%d %H:%M:%S')
                minutes = int((now - entry_dt).total_seconds() // 60)
                con.execute('UPDATE parking_records SET exit_time=?, duration_minutes=? WHERE id=?', (stamp, minutes, row[0]))
                self.status.config(text=f'Sortie enregistrée : {plate} - Durée : {minutes} min')
        self.refresh_table()

    def refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        with sqlite3.connect(DB_NAME) as con:
            rows = con.execute('SELECT plate, entry_time, exit_time, duration_minutes FROM parking_records ORDER BY id DESC').fetchall()
        for plate, entry, exit_time, duration in rows:
            state = 'En cours' if exit_time is None else 'Terminé'
            self.tree.insert('', 'end', values=(plate, entry, exit_time or '-', duration if duration is not None else '-', state))

    def delete_record(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo('Sélection', 'Sélectionnez une ligne à supprimer.')
            return
        plate, entry, *_ = self.tree.item(selected[0], 'values')
        if messagebox.askyesno('Confirmation', 'Supprimer cet enregistrement ?'):
            with sqlite3.connect(DB_NAME) as con:
                con.execute('DELETE FROM parking_records WHERE plate=? AND entry_time=?', (plate, entry))
            self.refresh_table()

    def close(self):
        self.stop_camera()
        self.root.destroy()

if __name__ == '__main__':
    root = tk.Tk()
    app = ParkingApp(root)
    root.mainloop()
