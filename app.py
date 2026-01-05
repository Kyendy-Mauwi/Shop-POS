from tkinter import ttk, messagebox, simpledialog, filedialog
import tkinter as tk
import sqlite3
import pandas as pd
from supabase import create_client
from datetime import datetime
import os
import threading
import win32print 
from lipana import Lipana 

# ==========================================
# UPDATED CLIENT CONFIGURATION
# ==========================================
URL = "https://llayuhozckyudnppdyzu.supabase.co".strip()
KEY = "sb_publishable_1LzvSfd62KF-S5Co9KDGhQ_aLhOPkNm".strip()
supabase = create_client(URL, KEY)

# Lipana M-Pesa (Set to sandbox for testing)
LIPANA_API_KEY = "your_api_key_here" 
lipana = Lipana(api_key=LIPANA_API_KEY, environment='sandbox') 
# ==========================================

class ShopPOS:
    def __init__(self, root):
        self.root = root
        self.db_path = None
        self.selected_printer = None
        
        # Initial launch window
        self.root.withdraw()
        self.select_database_on_start()
        
        if not self.db_path:
            self.root.destroy(); return

        # Main UI Setup
        self.root.deiconify() 
        self.root.title(f"SHOP POS - [{os.path.basename(self.db_path)}]")
        self.root.geometry("1280x850") 
        self.root.configure(bg="white")

        self.init_offline_db()

        # --- HEADER ---
        header = tk.Frame(root, bg="white")
        header.pack(fill="x", pady=10)
        
        try:
            self.logo_img = tk.PhotoImage(file="Shop Logo.png").subsample(5, 5)
            tk.Label(header, image=self.logo_img, bg="white").pack(side="left", padx=20)
        except:
            tk.Label(header, text="SHOP", font=("Arial", 24), bg="white").pack(side="left", padx=20)

        tk.Label(header, text="Shop Name", font=("Arial", 24, "bold"), bg="white", fg="#000000").pack(side="left")
        
        info_box = tk.Frame(header, bg="white")
        info_box.pack(side="right", padx=20)
        self.printer_status_lbl = tk.Label(info_box, text=f"🖨️ {self.selected_printer[:20]}", fg="#000000", bg="white", font=("Arial", 9, "bold"))
        self.printer_status_lbl.pack()
        
        btn_frame = tk.Frame(info_box, bg="white")
        btn_frame.pack()
        tk.Button(btn_frame, text="🔄 CHANGE PRINTER", command=self.change_printer_mid_session, 
                  bg="#FFFFFF", fg="black", font=("Arial", 8), bd=0, padx=5).pack(side="left", padx=2)
        tk.Button(btn_frame, text="⚙️ SWITCH DB", command=self.select_database_on_start, 
                  bg="#ff9d00", fg="white", font=("Arial", 8), bd=0, padx=5).pack(side="left", padx=2)

        # --- SCANNER BAR ---
        scanner_frame = tk.Frame(root, bg="#000000", pady=10)
        scanner_frame.pack(fill="x")
        self.barcode_ent = tk.Entry(scanner_frame, text="Barcode No.", font=("Consolas", 20), width=35, bg="#ffffff", bd=0)
        self.barcode_ent.pack(padx=20)
        self.barcode_ent.focus_set() 
        self.barcode_ent.bind("<Return>", self.add_by_barcode)

        # --- MAIN AREA ---
        main_layout = tk.Frame(root, bg="white")
        main_layout.pack(fill="both", expand=True, padx=20, pady=10)

        # Inventory (Left)
        inv_frame = tk.LabelFrame(main_layout, text=" Inventory ", bg="white", font=("Arial", 10, "bold"))
        inv_frame.pack(side="left", fill="both", expand=True, padx=5)
        
        self.search_ent = tk.Entry(inv_frame, font=("Arial", 14), bg="#f8f9fa")
        self.search_ent.pack(fill="x", padx=10, pady=10)
        self.search_ent.bind("<KeyRelease>", lambda e: self.load_inventory())

        self.inv_tree = ttk.Treeview(inv_frame, columns=("Name", "Price"), show="headings")
        self.inv_tree.heading("Name", text="PRODUCT NAME"); self.inv_tree.heading("Price", text="PRICE (KES)")
        self.inv_tree.pack(fill="both", expand=True, padx=10)
        
        tk.Button(inv_frame, text="ADD TO CART ➔", bg="#ff9d00", fg="white", font=("Arial", 14, "bold"), height=2, command=self.add_to_cart, bd=0).pack(fill="x", padx=10, pady=10)

        # Cart (Right)
        cart_frame = tk.LabelFrame(main_layout, text=" Shopping Cart ", bg="white", font=("Arial", 10, "bold"))
        cart_frame.pack(side="right", fill="both", expand=True, padx=5)
        
        self.cart_tree = ttk.Treeview(cart_frame, columns=("Name", "Qty", "Total"), show="headings")
        self.cart_tree.heading("Name", text="ITEM"); self.cart_tree.heading("Qty", text="QTY"); self.cart_tree.heading("Total", text="TOTAL")
        self.cart_tree.pack(fill="both", expand=True, padx=10)
        
        tk.Button(cart_frame, text="REMOVE ITEM ✖", bg="#ff1900", fg="white", font=("Arial", 14, "bold"), height=2, command=self.remove_from_cart, bd=0).pack(fill="x", padx=10, pady=10)

        # --- FOOTER ---
        footer = tk.Frame(root, bg="#ecf0f1", pady=25)
        footer.pack(fill="x")
        
        tk.Label(footer, text="Qty:", font=("Arial", 14, "bold"), bg="#ecf0f1").pack(side="left", padx=(20, 5))
        self.qty_spin = tk.Spinbox(footer, from_=1, to=1000, font=("Arial", 20, "bold"), width=5)
        self.qty_spin.pack(side="left")
        self.reset_qty()

        self.pay_mode = ttk.Combobox(footer, values=["Cash", "M-Pesa", "Card"], font=("Arial", 18), state="readonly", width=10)
        self.pay_mode.set("Cash"); self.pay_mode.pack(side="left", padx=20)

        self.total_lbl = tk.Label(footer, text="TOTAL: KES 0.00", font=("Arial", 28, "bold"), fg="#000000", bg="#ecf0f1")
        self.total_lbl.pack(side="left", padx=40)

        tk.Button(footer, text="COMPLETE SALE", bg="#ff9d00", fg="white", font=("Arial", 18, "bold"), width=15, height=2, command=self.checkout, bd=0).pack(side="right", padx=20)

        self.load_inventory()
        self.periodic_sync()

    # --- SETUP & HELPERS ---
    def reset_qty(self):
        self.qty_spin.delete(0, 'end')
        self.qty_spin.insert(0, "1")

    def change_printer_mid_session(self):
        cp_win = tk.Toplevel(self.root); cp_win.title("SWITCH PRINTER"); cp_win.geometry("400x250"); cp_win.grab_set()
        tk.Label(cp_win, text="Select New Printer:", font=("Arial", 10, "bold")).pack(pady=20)
        printers = [p[2] for p in win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS)]
        p_dropdown = ttk.Combobox(cp_win, values=printers, state="readonly", width=40)
        p_dropdown.set(self.selected_printer if self.selected_printer in printers else printers[0])
        p_dropdown.pack(pady=5)
        def save_new_printer():
            selection = p_dropdown.get()
            if selection:
                self.selected_printer = selection
                win32print.SetDefaultPrinter(self.selected_printer)
                self.printer_status_lbl.config(text=f"🖨️ {self.selected_printer[:20]}")
                messagebox.showinfo("Success", f"Printer changed to: {selection}"); cp_win.destroy()
        tk.Button(cp_win, text="CONFIRM SWITCH", bg="#ff9d00", fg="white", command=save_new_printer, pady=10).pack(pady=20)

    def select_database_on_start(self):
        db_win = tk.Toplevel(self.root); db_win.title("SHOP SETUP"); db_win.geometry("450x500"); db_win.grab_set()
        tk.Label(db_win, text="Select Printer", font=("Arial", 11, "bold")).pack(pady=10)
        printers = [p[2] for p in win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS)]
        p_combo = ttk.Combobox(db_win, values=printers, state="readonly", width=40)
        try: p_combo.set(win32print.GetDefaultPrinter())
        except: p_combo.set(printers[0] if printers else "")
        p_combo.pack(pady=5)
        tk.Label(db_win, text="Select Database", font=("Arial", 11, "bold")).pack(pady=20)
        def finalize(path):
            self.selected_printer = p_combo.get(); win32print.SetDefaultPrinter(self.selected_printer)
            self.db_path = path; db_win.destroy()
        def import_file():
            f_path = filedialog.askopenfilename(filetypes=[("Excel/CSV", "*.xlsx *.csv")])
            if not f_path: return
            db_save = filedialog.asksaveasfilename(defaultextension=".db")
            if not db_save: return
            try:
                if f_path.endswith('.xlsx'): df = pd.read_excel(f_path)
                else:
                    try: df = pd.read_csv(f_path, encoding='utf-8')
                    except UnicodeDecodeError: df = pd.read_csv(f_path, encoding='latin-1')
                conn = sqlite3.connect(db_save)
                df.to_sql('inventory', conn, if_exists='replace', index=False)
                conn.execute("CREATE TABLE IF NOT EXISTS offline_queue (id INTEGER PRIMARY KEY, item_name TEXT, qty INTEGER, total REAL, payment TEXT, synced INTEGER DEFAULT 0)")
                conn.close(); finalize(db_save)
            except Exception as e: messagebox.showerror("Import Error", str(e))
        tk.Button(db_win, text="📂 OPEN BRANCH DATABASE", width=30, pady=10, command=lambda: finalize(filedialog.askopenfilename(filetypes=[("SQLite DB", "*.db")]))).pack(pady=5)
        tk.Button(db_win, text="📥 NEW IMPORT (EXCEL/CSV)", width=30, pady=10, bg="#ff9d00", fg="white", command=import_file).pack(pady=5)
        self.root.wait_window(db_win)

    def load_inventory(self):
        q = self.search_ent.get()
        try:
            with sqlite3.connect(self.db_path) as conn:
                res = conn.execute("SELECT Name, Price FROM inventory WHERE Name LIKE ?", (f'%{q}%',)).fetchall()
                self.inv_tree.delete(*self.inv_tree.get_children())
                for r in res: self.inv_tree.insert("", "end", values=r)
        except: pass

    # --- PREVIEW & PRINT ---
    def show_receipt_preview(self, receipt_text):
        preview_win = tk.Toplevel(self.root); preview_win.title("RECEIPT PREVIEW"); preview_win.geometry("400x650"); preview_win.grab_set()
        tk.Label(preview_win, text="SALE COMPLETED", font=("Arial", 12, "bold"), fg="#000000").pack(pady=10)
        txt_box = tk.Text(preview_win, font=("Courier", 10), height=25, width=40, bg="#f9f9f9", padx=10, pady=10)
        txt_box.insert("1.0", receipt_text); txt_box.config(state="disabled"); txt_box.pack(pady=5)
        def perform_print():
            with open("last_receipt.txt", "w") as f: f.write(receipt_text)
            try: os.startfile("last_receipt.txt", "print"); preview_win.destroy()
            except: messagebox.showerror("Print Error", "Check printer or .txt association.")
        tk.Button(preview_win, text="🖨️ PRINT RECEIPT", bg="#ff9d00", fg="white", font=("Arial", 14, "bold"), height=2, width=25, command=perform_print).pack(pady=10)
        tk.Button(preview_win, text="CLOSE", command=preview_win.destroy).pack()

    def checkout(self):
        rows = self.cart_tree.get_children()
        if not rows: return
        pm = self.pay_mode.get(); total_amt = sum(float(self.cart_tree.item(c)['values'][2]) for c in rows)
        if pm == "M-Pesa":
            phone = simpledialog.askstring("M-Pesa", "Customer Phone:")
            if phone: 
                try: lipana.transactions.initiate_stk_push(phone=phone, amount=int(total_amt), account_reference='Shop')
                except: pass
        with sqlite3.connect(self.db_path) as conn:
            for r in rows:
                v = self.cart_tree.item(r)['values']
                conn.execute("INSERT INTO offline_queue (item_name, qty, total, payment) VALUES (?, ?, ?, ?)", (v[0], v[1], v[2], pm))
        receipt_text = f"   Shop\nDate: {datetime.now().strftime('%Y-%m-%d %H:%M')}\nPay: {pm}\n" + "-"*20 + "\n"
        for r in rows:
            v = self.cart_tree.item(r)['values']
            receipt_text += f"{v[0][:12]:<12} {v[1]} {float(v[2]):>7.0f}\n"
        receipt_text += "-"*20 + f"\nTOTAL: KES {total_amt:,.2f}"
        self.cart_tree.delete(*rows); self.update_total(); self.reset_qty(); self.show_receipt_preview(receipt_text)
        threading.Thread(target=self.sync_to_cloud, daemon=True).start()

    def sync_to_cloud(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                unsynced = conn.execute("SELECT id, item_name, qty, total, payment FROM offline_queue WHERE synced = 0").fetchall()
                for rec in unsynced:
                    supabase.table("sales_cloud").insert({"item_name": rec[1], "quantity": rec[2], "total_price": rec[3], "payment_method": rec[4]}).execute()
                    conn.execute("UPDATE offline_queue SET synced = 1 WHERE id = ?", (rec[0],))
        except: pass

    def init_offline_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS offline_queue (id INTEGER PRIMARY KEY, item_name TEXT, qty INTEGER, total REAL, payment TEXT, synced INTEGER DEFAULT 0)")

    def add_by_barcode(self, event):
        bc = self.barcode_ent.get().strip()
        with sqlite3.connect(self.db_path) as conn:
            item = conn.execute("SELECT Name, Price FROM inventory WHERE Barcode = ?", (bc,)).fetchone()
        if item:
            q = int(self.qty_spin.get())
            self.cart_tree.insert("", "end", values=(item[0], q, float(item[1])*q))
            self.update_total(); self.barcode_ent.delete(0, 'end'); self.reset_qty()

    def add_to_cart(self):
        sel = self.inv_tree.selection()
        if sel:
            it = self.inv_tree.item(sel)['values']
            q = int(self.qty_spin.get())
            self.cart_tree.insert("", "end", values=(it[0], q, float(it[1])*q))
            self.update_total(); self.reset_qty()

    def remove_from_cart(self):
        for i in self.cart_tree.selection(): self.cart_tree.delete(i)
        self.update_total()

    def update_total(self):
        t = sum(float(self.cart_tree.item(c)['values'][2]) for c in self.cart_tree.get_children())
        self.total_lbl.config(text=f"TOTAL: KES {t:,.2f}")

    def periodic_sync(self):
        threading.Thread(target=self.sync_to_cloud, daemon=True).start()
        self.root.after(60000, self.periodic_sync)

if __name__ == "__main__":

    root = tk.Tk(); app = ShopPOS(root); root.mainloop()
