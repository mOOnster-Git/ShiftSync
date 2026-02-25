import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import customtkinter as ctk 
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import os
import io
import datetime
import json
import re

# ==========================================================
# 프로그램 정보 및 설정
# ==========================================================
PROGRAM_NAME = "Shift Sync" # [수정] 모던 UI 에디션 문구 제거
VERSION = "v4.4" 
CREATOR = "mOOnster"

# 기본 설정용 구글 시트 ID
DEFAULT_SPREADSHEET_ID = "1RQPJ5hfNEMoUffswVEoNJr86gxTa1FxhpcGctEvyM_I"

# 앱 데이터 저장 경로
APP_DIR = os.path.join(os.getenv('APPDATA', os.path.expanduser('~')), 'ShiftSync')
if not os.path.exists(APP_DIR):
    os.makedirs(APP_DIR)
CONFIG_FILE = os.path.join(APP_DIR, "config.json")

# CustomTkinter 기본 테마 설정
ctk.set_appearance_mode("Light")  
ctk.set_default_color_theme("blue")  

class CreateToolTip(object):
    def __init__(self, widget, text='widget info'):
        self.widget = widget
        self.text = text
        self.tw = None
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.close)

    def enter(self, event=None):
        x, y, cx, cy = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 20
        self.tw = tk.Toplevel(self.widget)
        self.tw.wm_overrideredirect(True)
        self.tw.wm_geometry("+%d+%d" % (x, y))
        label = tk.Label(self.tw, text=self.text, justify='left',
                       background="#1E293B", fg="white", relief='flat',
                       font=("맑은 고딕", 9, "normal"), padx=10, pady=5)
        label.pack(ipadx=1)

    def close(self, event=None):
        if self.tw:
            self.tw.destroy()

class ShiftSyncApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{PROGRAM_NAME} {VERSION}")
        self.root.geometry("1000x780")
        self.root.minsize(900, 700)
        
        self.bot_email = "연결된 키 없음"
        self.PLACEHOLDER_TEXT = "💡 리스트 선택 후 요청사항을 입력하세요. (더블클릭 시 직접 수정 가능)"
        
        config = self.load_config()
        self.key_file_path = config.get("key_path", "")
        self.key_raw_text = config.get("key_raw_text", "")
        self.saved_sheet_url = config.get("sheet_url", f"https://docs.google.com/spreadsheets/d/{DEFAULT_SPREADSHEET_ID}/edit")
        
        self.main_frame = ctk.CTkFrame(root, fg_color="transparent")
        self.main_frame.pack(fill=ctk.BOTH, expand=True, padx=20, pady=15)
        
        self.create_top_section()
        self.create_middle_section()
        self.create_bottom_section()

        self.check_initial_status()

    def check_initial_status(self):
        self.update_key_display()
        if "@" in self.bot_email: self.log(f"▶ {PROGRAM_NAME} 가동 준비 완료")
        else: self.log(f"⚠️ [주의] 인증 키가 설정되지 않았습니다.")

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f: return json.load(f)
            except: return {}
        return {}

    def save_config(self):
        data = {
            "key_path": self.key_file_path, 
            "key_raw_text": self.key_raw_text, 
            "sheet_url": self.saved_sheet_url
        }
        with open(CONFIG_FILE, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=4)

    def create_top_section(self):
        header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        header_frame.pack(fill=ctk.X, pady=(0, 15))
        
        bot_info_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        bot_info_frame.pack(side=tk.LEFT)
        
        ctk.CTkLabel(bot_info_frame, text="🤖 봇 계정:", font=ctk.CTkFont(family="맑은 고딕", size=13, weight="bold")).pack(side=tk.LEFT)
        self.lbl_bot_email = ctk.CTkLabel(bot_info_frame, text=self.bot_email, font=ctk.CTkFont(family="맑은 고딕", size=13), text_color="#2563EB", cursor="hand2")
        self.lbl_bot_email.pack(side=tk.LEFT, padx=(5, 5))
        self.lbl_bot_email.bind("<Button-1>", lambda e: self.copy_bot_email())
        
        lbl_info_icon = ctk.CTkLabel(bot_info_frame, text="ⓘ", font=ctk.CTkFont(size=14, weight="bold"), text_color="#64748B", cursor="hand2")
        lbl_info_icon.pack(side=tk.LEFT)
        CreateToolTip(lbl_info_icon, "⚠️ 시트 공유 방법: 봇 계정 메일을 구글 시트 [공유]에서 [편집자]로 초대하세요.")
        
        key_status_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        key_status_frame.pack(side=tk.RIGHT)
        
        self.lbl_key_status = ctk.CTkLabel(key_status_frame, text="확인 중...", font=ctk.CTkFont(family="맑은 고딕", size=12))
        self.lbl_key_status.pack(side=tk.LEFT, padx=(0, 10))
        
        btn_settings = ctk.CTkButton(key_status_frame, text="⚙️ 환경 설정", command=self.open_settings, font=ctk.CTkFont(family="맑은 고딕", size=12, weight="bold"), width=110, fg_color="#E2E8F0", text_color="#0F172A", hover_color="#CBD5E1")
        btn_settings.pack(side=tk.RIGHT)
        self.update_key_display()

    def create_middle_section(self):
        content_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        content_frame.pack(fill=ctk.BOTH, expand=True)
        
        left_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
        left_frame.pack(side=tk.LEFT, fill=ctk.BOTH, expand=True, padx=(0, 15))
        
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview.Heading", font=("맑은 고딕", 10, "bold"), background="#F1F5F9", foreground="#0F172A", relief="flat", padding=5)
        style.configure("Treeview", font=("맑은 고딕", 10), rowheight=30, borderwidth=0, relief="flat", background="#FFFFFF", fieldbackground="#FFFFFF")
        style.map('Treeview', background=[('selected', '#DBEAFE')], foreground=[('selected', '#1E3A8A')])
        
        tree_frame = ctk.CTkFrame(left_frame, corner_radius=8, fg_color="#FFFFFF", border_width=1, border_color="#E2E8F0")
        tree_frame.pack(side=tk.TOP, fill=ctk.BOTH, expand=True, pady=(0, 10))
        
        columns = ("date", "shop", "task", "assignee", "status", "request")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", selectmode="browse")
        
        self.tree.heading("date", text="날짜")
        self.tree.heading("shop", text="상호")
        self.tree.heading("task", text="업무")
        self.tree.heading("assignee", text="담당인원")
        self.tree.heading("status", text="종료여부") 
        self.tree.heading("request", text="📌 요청사항 (더블클릭)") 
        
        self.tree.column("date", width=90, anchor="center")
        self.tree.column("shop", width=120, anchor="center")
        self.tree.column("task", width=150, anchor="w")
        self.tree.column("assignee", width=70, anchor="center")
        self.tree.column("status", width=70, anchor="center")
        self.tree.column("request", width=220, anchor="w")
        
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(2,0), pady=2)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=2, padx=(0,2))
        
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
        self.tree.bind("<Double-1>", self.on_tree_double_click)
        self.tree.bind("<Button-1>", self.on_tree_click) 
        
        self.entry_request = ctk.CTkEntry(
            left_frame, 
            font=ctk.CTkFont(family="맑은 고딕", size=13), 
            height=45, 
            corner_radius=8,
            placeholder_text=self.PLACEHOLDER_TEXT, 
            placeholder_text_color="#64748B", 
            border_color="#CBD5E1",
            fg_color="#FFFBEB",
            text_color="#0F172A"
        )
        self.entry_request.pack(fill=tk.X, side=tk.BOTTOM)
        self.entry_request.bind("<KeyRelease>", self.update_tree_request_from_text)
        
        right_frame = ctk.CTkFrame(content_frame, width=200, fg_color="transparent")
        right_frame.pack(side=tk.RIGHT, fill=tk.Y)
        right_frame.pack_propagate(False) 
        
        btn_load = ctk.CTkButton(
            right_frame, 
            text="불러오기\n(전체 갱신)", 
            command=self.load_tasks, 
            font=ctk.CTkFont(family="맑은 고딕", size=16, weight="bold"),
            fg_color="#2563EB", 
            hover_color="#1D4ED8",
            corner_radius=12
        )
        btn_load.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        btn_send = ctk.CTkButton(
            right_frame, 
            text="개인별 탭\n일괄 전송", 
            command=self.send_all_requests, 
            font=ctk.CTkFont(family="맑은 고딕", size=16, weight="bold"),
            fg_color="#16A34A", 
            hover_color="#15803D",
            corner_radius=12
        )
        btn_send.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

    def set_entry_text(self, text=""):
        self.entry_request.delete(0, "end")
        if text:
            self.entry_request.insert(0, text)
        else:
            self.entry_request.focus_set()
            self.tree.focus_set()

    def on_tree_select(self, event):
        selected_item = self.tree.selection()
        if not selected_item: return
        item_values = self.tree.item(selected_item[0], "values")
        self.set_entry_text(item_values[5])

    def on_tree_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell": return
        column = self.tree.identify_column(event.x)
        if column == "#5": 
            item_id = self.tree.identify_row(event.y)
            if not item_id: return
            current_vals = list(self.tree.item(item_id, "values"))
            current_status = current_vals[4]
            current_vals[4] = "☑" if current_status == "☐" else "☐"
            self.tree.item(item_id, values=current_vals)

    def on_tree_double_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell": return
        column = self.tree.identify_column(event.x)
        if column != "#6": return 
            
        item_id = self.tree.identify_row(event.y)
        if not item_id: return
        bbox = self.tree.bbox(item_id, column)
        if not bbox: return
        x, y, width, height = bbox
        current_value = self.tree.item(item_id, "values")[5]

        entry = ctk.CTkEntry(self.tree, font=ctk.CTkFont(family="맑은 고딕", size=11), corner_radius=0, border_width=2, border_color="#2563EB", width=width, height=height)
        entry.place(x=x, y=y)
        entry.insert(0, current_value)
        entry.select_range(0, tk.END)
        entry.focus_set()

        def save_edit(event=None):
            new_value = entry.get()
            current_values = list(self.tree.item(item_id, "values"))
            current_values[5] = new_value 
            self.tree.item(item_id, values=current_values)
            if self.tree.selection() and self.tree.selection()[0] == item_id:
                self.set_entry_text(new_value)
            entry.destroy()

        def cancel_edit(event=None): entry.destroy()
        entry.bind("<Return>", save_edit)
        entry.bind("<FocusOut>", save_edit) 
        entry.bind("<Escape>", cancel_edit)
 
    def update_tree_request_from_text(self, event):
        selected_item = self.tree.selection()
        if not selected_item: return
        new_text = self.entry_request.get()
            
        current_values = list(self.tree.item(selected_item[0], "values"))
        current_values[5] = new_text
        self.tree.item(selected_item[0], values=current_values)

    def create_bottom_section(self):
        bottom_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        bottom_frame.pack(fill=ctk.BOTH, expand=False, pady=(15,0))
        
        self.log_box = ctk.CTkTextbox(
            bottom_frame, 
            font=ctk.CTkFont(family="Consolas", size=11), 
            height=120, 
            fg_color="#1E293B", 
            text_color="#F8FAFC",
            corner_radius=8,
            state="disabled"
        )
        self.log_box.pack(fill=ctk.BOTH, expand=True)
        
        footer = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        footer.pack(fill=ctk.X, pady=(5,0))
        ctk.CTkLabel(footer, text=f"제작자: {CREATOR}", font=ctk.CTkFont(family="맑은 고딕", size=11), text_color="#94A3B8").pack(anchor="e")

    def update_key_display(self):
        key_content = None
        if self.key_file_path and os.path.exists(self.key_file_path):
            try:
                with open(self.key_file_path, 'r') as f: key_content = json.load(f)
            except: pass
        if not key_content and self.key_raw_text:
            try: key_content = json.loads(self.key_raw_text)
            except: pass
        if key_content:
            email = key_content.get("client_email")
            if email:
                self.bot_email = email
                self.lbl_bot_email.configure(text=self.bot_email, text_color="#2563EB")
                self.lbl_key_status.configure(text="✅ 인증 완료", text_color="#16A34A")
                return
        self.bot_email = "잘못된 키" if (self.key_file_path or self.key_raw_text) else "연결된 키 없음"
        self.lbl_bot_email.configure(text=self.bot_email, text_color="#DC2626" if "잘못된" in self.bot_email else "#64748B")
        self.lbl_key_status.configure(text="❌ 키 미등록", text_color="#DC2626")

    def open_settings(self):
        win = ctk.CTkToplevel(self.root)
        win.title("⚙️ 시스템 환경 설정")
        win.geometry("550x500")
        win.transient(self.root)
        
        ctk.CTkLabel(win, text="🔗 대상 시트 주소 (근무표)", font=ctk.CTkFont(family="맑은 고딕", size=14, weight="bold"), text_color="#0F172A").pack(anchor="w", padx=20, pady=(20, 5))
        
        url_frame = ctk.CTkFrame(win, fg_color="transparent")
        url_frame.pack(fill=ctk.X, padx=20)
        
        self.settings_url_entry = ctk.CTkEntry(url_frame, font=ctk.CTkFont(family="맑은 고딕", size=12), height=35)
        self.settings_url_entry.pack(side=tk.LEFT, fill=ctk.X, expand=True, padx=(0, 10))
        self.settings_url_entry.insert(0, self.saved_sheet_url)
        
        btn_save_url = ctk.CTkButton(url_frame, text="주소 저장", width=80, command=self.save_url_from_settings, font=ctk.CTkFont(family="맑은 고딕", size=12, weight="bold"), fg_color="#16A34A", hover_color="#15803D")
        btn_save_url.pack(side=tk.RIGHT)

        ctk.CTkLabel(win, text="────────────────────────────────────────", text_color="#CBD5E1").pack(pady=15)

        ctk.CTkLabel(win, text="🔑 구글 서비스 계정 인증 (JSON)", font=ctk.CTkFont(family="맑은 고딕", size=14, weight="bold"), text_color="#0F172A").pack(anchor="w", padx=20, pady=(5, 5))
        
        ctk.CTkLabel(win, text="[방법 1] 파일 선택", font=ctk.CTkFont(family="맑은 고딕", size=12, weight="bold")).pack(anchor="w", padx=30, pady=(10, 5))
        ctk.CTkButton(win, text="📂 JSON 키 파일 찾기", command=lambda: self.select_key_file_internal(win), fg_color="#475569", hover_color="#334155").pack(anchor="w", padx=40)
        
        ctk.CTkLabel(win, text="[방법 2] 직접 붙여넣기", font=ctk.CTkFont(family="맑은 고딕", size=12, weight="bold")).pack(anchor="w", padx=30, pady=(15, 5))
        text_area = ctk.CTkTextbox(win, height=100, corner_radius=6, border_width=1, border_color="#CBD5E1")
        text_area.pack(fill=ctk.X, padx=30)
        if self.key_raw_text: text_area.insert("1.0", self.key_raw_text)
        
        ctk.CTkButton(win, text="💾 텍스트 키 저장", command=lambda: self.save_raw_key_internal(win, text_area.get("1.0", tk.END)), fg_color="#2563EB", hover_color="#1D4ED8").pack(pady=15)

    def save_url_from_settings(self):
        self.saved_sheet_url = self.settings_url_entry.get().strip()
        self.save_config()
        messagebox.showinfo("저장 완료", "시트 주소가 안전하게 반영되었습니다.")

    def select_key_file_internal(self, win):
        file_path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if file_path:
            self.key_file_path = file_path; self.key_raw_text = ""; self.save_config(); self.update_key_display()
            self.log("✅ 인증 키 파일 설정 완료! ▶ 가동 준비 완료"); win.destroy()

    def save_raw_key_internal(self, win, text):
        try:
            json.loads(text.strip()); self.key_raw_text = text.strip(); self.key_file_path = ""; self.save_config(); self.update_key_display()
            self.log("✅ 텍스트 키 저장 완료! ▶ 가동 준비 완료"); win.destroy()
        except: messagebox.showerror("오류", "형식이 잘못되었습니다.")

    def copy_bot_email(self):
        if "@" in self.bot_email:
            self.root.clipboard_clear(); self.root.clipboard_append(self.bot_email); messagebox.showinfo("완료", "복사되었습니다.")

    def log(self, message):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"{message}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")
        self.root.update()

    def get_gspread_client(self):
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        if self.key_file_path: creds = Credentials.from_service_account_file(self.key_file_path, scopes=scope)
        else: creds = Credentials.from_service_account_info(json.loads(self.key_raw_text), scopes=scope)
        return gspread.authorize(creds)

    def get_target_spreadsheet_id(self):
        url = self.saved_sheet_url 
        if not url: return DEFAULT_SPREADSHEET_ID
        
        match = re.search(r'/d/([a-zA-Z0-9-_]+)', url)
        if match: return match.group(1)
        
        if len(url) > 20 and "http" not in url: return url
        
        return DEFAULT_SPREADSHEET_ID

    def get_target_worksheet_dynamic(self, doc):
        names_to_try = ["근무표의 사본", "근무표사본", "근무표", "Sheet1", "시트1"]
        for name in names_to_try:
            try: return doc.worksheet(name)
            except: pass
        return doc.get_worksheet(0)

    def load_tasks(self):
        self.save_config() 
        self.log(f"\n[작업 시작] 미마감 업무를 모두 불러옵니다...")
        
        for item in self.tree.get_children(): self.tree.delete(item)
        
        self.set_entry_text("") 
            
        try:
            gc = self.get_gspread_client()
            sheet_id = self.get_target_spreadsheet_id()
            doc = gc.open_by_key(sheet_id)
            
            try: sheet = self.get_target_worksheet_dynamic(doc)
            except Exception as e: self.log(f" ❌ 원본 시트를 찾을 수 없습니다: {e}"); return

            all_values = sheet.get_all_values()
            if not all_values or len(all_values) < 7: 
                self.log(" ⚠️ 시트에 유효한 데이터가 없습니다."); return
            
            task_row = all_values[2] 
            header_row_idx = -1
            header_row = []
            
            for i in range(2, min(10, len(all_values))):
                row_str = [str(x).strip() for x in all_values[i]]
                if "담당인원" in row_str:
                    header_row_idx = i
                    header_row = row_str
                    break
            
            if header_row_idx == -1:
                self.log(" ⚠️ '담당인원' 헤더 행을 찾을 수 없습니다."); return

            assignee_cols = [i for i, x in enumerate(header_row) if x == "담당인원"]
            count = 0
            data_start_idx = header_row_idx + 2
            
            for r_idx in range(data_start_idx, len(all_values)):
                row = all_values[r_idx]
                if len(row) < 2: continue
                date_val = row[0].strip()
                shop_val = row[1].strip()
                if not date_val: continue

                for c_idx in assignee_cols:
                    if c_idx + 1 >= len(row): continue
                    assignee = row[c_idx].strip()
                    if assignee.upper() in ["TRUE", "FALSE"]: continue
                    status = str(row[c_idx+1]).strip().upper()
                    
                    if assignee and status == "FALSE":
                        task_name = task_row[c_idx].strip() if c_idx < len(task_row) else f"업무({c_idx})"
                        item_id = f"{r_idx + 1}_{c_idx + 1}"
                        values = (date_val, shop_val, task_name, assignee, "☐", "")
                        self.tree.insert("", "end", iid=item_id, values=values)
                        count += 1
            
            self.log(f" ✅ 총 {count}건의 미마감 업무를 불러왔습니다.")
            
        except Exception as e:
            self.log(f" ❌ 오류 발생: 주소가 올바른지 확인하세요.\n{e}")
            messagebox.showerror("오류", f"데이터를 불러오는 중 문제가 발생했습니다.\n우측 상단의 [환경 설정]에서 시트 주소(URL)가 올바른지 확인하세요.")

    def send_all_requests(self):
        self.save_config() 
        items = self.tree.get_children()
        if not items:
            messagebox.showinfo("알림", "전송할 데이터가 없습니다."); return

        if not messagebox.askyesno("전송 확인", f"총 {len(items)}건의 작업을 각 개인별 탭으로 나누어 전송하시겠습니까?"):
            return
            
        try:
            gc = self.get_gspread_client()
            sheet_id = self.get_target_spreadsheet_id()
            doc = gc.open_by_key(sheet_id)
            import gspread.utils 
            
            assignee_data = {}
            for item_id in items:
                vals = self.tree.item(item_id, "values")
                assignee = vals[3]
                if assignee not in assignee_data:
                    assignee_data[assignee] = []
                assignee_data[assignee].append((item_id, vals))

            tab_colors = [
                {"red": 0.8, "green": 0.9, "blue": 1.0}, 
                {"red": 1.0, "green": 0.9, "blue": 0.6}, 
                {"red": 0.8, "green": 1.0, "blue": 0.8}, 
                {"red": 1.0, "green": 0.8, "blue": 0.8}, 
                {"red": 0.9, "green": 0.8, "blue": 1.0}, 
                {"red": 1.0, "green": 0.8, "blue": 0.9}  
            ]
            color_idx = 0

            headers = ["날짜", "상호", "업무", "담당인원", "요청사항", "종료여부"]
            all_checkbox_requests = []
            
            self.log(" 🚀 개인별 탭 생성을 시작합니다...")
            for assignee, tasks in assignee_data.items():
                sheet_name = f"{assignee}(근무요청)" 
                try:
                    req_sheet = doc.worksheet(sheet_name)
                    req_sheet.clear() 
                except gspread.WorksheetNotFound:
                    req_sheet = doc.add_worksheet(title=sheet_name, rows=100, cols=6)

                rows_to_append = [headers]
                for _, vals in tasks:
                    is_closed = True if vals[4] == "☑" else False 
                    rows_to_append.append([vals[0], vals[1], vals[2], vals[3], vals[5], is_closed])
                
                req_sheet.update(values=rows_to_append, range_name='A1', value_input_option='USER_ENTERED')
                
                current_color = tab_colors[color_idx % len(tab_colors)]
                color_idx += 1

                all_checkbox_requests.append({
                    "setDataValidation": {
                        "range": {
                            "sheetId": req_sheet.id,
                            "startRowIndex": 1,
                            "endRowIndex": len(rows_to_append),
                            "startColumnIndex": 5, 
                            "endColumnIndex": 6
                        },
                        "rule": {"condition": {"type": "BOOLEAN"}, "showCustomUi": True}
                    }
                })
                
                all_checkbox_requests.append({
                    "updateSheetProperties": {
                        "properties": {
                            "sheetId": req_sheet.id,
                            "tabColor": current_color
                        },
                        "fields": "tabColor"
                    }
                })
                self.log(f"   - '{sheet_name}' 탭 전송 완료.")

            org_sheet = self.get_target_worksheet_dynamic(doc)
            updates = []
            
            for item_id in items:
                vals = self.tree.item(item_id, "values")
                is_closed = True if vals[4] == "☑" else False 
                r_str, c_str = item_id.split('_')
                r, c = int(r_str), int(c_str)
                status_col = c + 1
                cell_a1 = gspread.utils.rowcol_to_a1(r, status_col)
                updates.append({'range': cell_a1, 'values': [[is_closed]]})
                
                all_checkbox_requests.append({
                    "setDataValidation": {
                        "range": {
                            "sheetId": org_sheet.id,
                            "startRowIndex": r - 1,
                            "endRowIndex": r,
                            "startColumnIndex": status_col - 1,
                            "endColumnIndex": status_col
                        },
                        "rule": {"condition": {"type": "BOOLEAN"}, "showCustomUi": True}
                    }
                })
            
            if updates:
                doc.batch_update({"requests": all_checkbox_requests})
                org_sheet.batch_update(updates, value_input_option='USER_ENTERED')
            
            for item in items: self.tree.delete(item)
            
            self.set_entry_text("") 
            
            self.log(f" ✅ 모든 개인 탭 갱신 및 원본 동기화가 완료되었습니다!")
            messagebox.showinfo("완료", "시트 전송 및 탭 색상 지정이 성공적으로 완료되었습니다.")

        except Exception as e:
            self.log(f" ❌ 전송 실패: {e}")
            messagebox.showerror("오류", f"전송 실패\n{e}")

if __name__ == "__main__":
    root = ctk.CTk() 
    app = ShiftSyncApp(root)
    root.mainloop()