import os
import struct
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional
import threading


class ScrollableFrame(ttk.Frame):
    def __init__(self, container, *args, **kwargs):
        super().__init__(container, *args, **kwargs)
        
        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.scrollable_frame.bind("<Enter>", self._bind_mousewheel)
        self.scrollable_frame.bind("<Leave>", self._unbind_mousewheel)

    def _bind_mousewheel(self, event):
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, event):
        self.canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")


class MainWindow:
    OPERATION_ENCRYPT = "encrypt"
    OPERATION_DECRYPT = "decrypt"
    OPERATION_TO_BINARY = "to_binary"
    OPERATION_FROM_BINARY = "from_binary"
    OPERATION_STEGANOGRAPHY_ENCRYPT = "steganography_encrypt"
    OPERATION_STEGANOGRAPHY_DECRYPT = "steganography_decrypt"

    def __init__(self, encrypt_func, decrypt_func, encrypt_bytes_func, decrypt_bytes_func,
                 to_binary_func, from_binary_func, text_to_binary_func, binary_to_text_func,
                 file_handler_factory):
        self.encrypt_func = encrypt_func
        self.decrypt_func = decrypt_func
        self.encrypt_bytes_func = encrypt_bytes_func
        self.decrypt_bytes_func = decrypt_bytes_func
        self.to_binary_func = to_binary_func
        self.from_binary_func = from_binary_func
        self.text_to_binary_func = text_to_binary_func
        self.binary_to_text_func = binary_to_text_func
        self.file_handler_factory = file_handler_factory
        
        self.root = tk.Tk()
        self.root.title("文件内容混淆与加密工具")
        
        self.current_file_path: Optional[str] = None
        self.current_handler = None
        self.carrier_image_path: Optional[str] = None
        self.is_processing = False
        
        self._setup_styles()
        self._setup_ui()
        
        self.root.update_idletasks()
        req_width = self.root.winfo_reqwidth()
        req_height = self.root.winfo_reqheight()
        
        initial_width = min(max(req_width + 50, 750), 900)
        initial_height = min(max(req_height + 50, 550), 700)
        
        self.root.geometry(f"{initial_width}x{initial_height}")
        self.root.minsize(650, 450)
        self.root.resizable(True, True)

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Title.TLabel', font=('Microsoft YaHei UI', 12, 'bold'))
        style.configure('Subtitle.TLabel', font=('Microsoft YaHei UI', 9))
        
        style.configure('Action.TButton', 
                       font=('Microsoft YaHei UI', 10, 'bold'),
                       padding=10,
                       background='#4CAF50',
                       foreground='white')
        style.map('Action.TButton',
                 background=[('active', '#45a049'), ('disabled', '#cccccc')],
                 foreground=[('disabled', '#999999')])
        
        style.configure('Browse.TButton', font=('Microsoft YaHei UI', 9), padding=3)
        style.configure('Tab.TNotebook', tabposition='n')

    def _setup_ui(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_label = ttk.Label(
            main_frame, 
            text="文件内容混淆与加密工具",
            style='Title.TLabel'
        )
        title_label.pack(pady=(0, 5))
        
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 5))
        
        self._create_encrypt_decrypt_tab()
        self._create_binary_tab()
        self._create_steganography_tab()
        
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=(0, 3))
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100,
            mode='determinate'
        )
        self.progress_bar.pack(fill=tk.X, padx=30)
        
        self.status_label = ttk.Label(
            main_frame,
            text="就绪 - 请选择操作模式并选择文件",
            style='Subtitle.TLabel',
            foreground='gray',
            anchor='center'
        )
        self.status_label.pack(fill=tk.X)
        
        self._update_status_for_tab()

    def _create_encrypt_decrypt_tab(self):
        scroll_frame = ScrollableFrame(self.notebook)
        self.notebook.add(scroll_frame, text="加密/解密")
        
        tab_frame = scroll_frame.scrollable_frame
        
        file_frame = ttk.LabelFrame(tab_frame, text="文件选择", padding="8")
        file_frame.pack(fill=tk.X, pady=5, padx=8)
        
        file_row = ttk.Frame(file_frame)
        file_row.pack(fill=tk.X)
        
        ttk.Label(file_row, text="选择文件:").pack(side=tk.LEFT, padx=(0, 8))
        
        self.enc_file_path_var = tk.StringVar()
        self.enc_file_entry = ttk.Entry(file_row, textvariable=self.enc_file_path_var, width=50)
        self.enc_file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        browse_btn = ttk.Button(
            file_row, 
            text="浏览", 
            command=self._browse_enc_file,
            style='Browse.TButton'
        )
        browse_btn.pack(side=tk.LEFT)
        
        self.enc_file_info_label = ttk.Label(
            file_frame, 
            text="",
            style='Subtitle.TLabel',
            foreground='gray'
        )
        self.enc_file_info_label.pack(fill=tk.X, pady=(5, 0))
        
        key_frame = ttk.LabelFrame(tab_frame, text="密钥设置", padding="8")
        key_frame.pack(fill=tk.X, pady=5, padx=8)
        
        key_row = ttk.Frame(key_frame)
        key_row.pack(fill=tk.X)
        
        ttk.Label(key_row, text="密钥:").pack(side=tk.LEFT, padx=(0, 8))
        
        self.enc_key_var = tk.StringVar()
        self.enc_key_entry = ttk.Entry(key_row, textvariable=self.enc_key_var, show='*', width=40)
        self.enc_key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        self.enc_show_key_var = tk.BooleanVar(value=False)
        show_key_check = ttk.Checkbutton(
            key_row,
            text="显示密钥",
            variable=self.enc_show_key_var,
            command=self._toggle_enc_key_visibility
        )
        show_key_check.pack(side=tk.LEFT)
        
        confirm_key_row = ttk.Frame(key_frame)
        confirm_key_row.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(confirm_key_row, text="确认密钥:").pack(side=tk.LEFT, padx=(0, 8))
        
        self.enc_confirm_key_var = tk.StringVar()
        self.enc_confirm_key_entry = ttk.Entry(
            confirm_key_row, 
            textvariable=self.enc_confirm_key_var, 
            show='*', 
            width=40
        )
        self.enc_confirm_key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        operation_frame = ttk.LabelFrame(tab_frame, text="操作模式", padding="8")
        operation_frame.pack(fill=tk.X, pady=5, padx=8)
        
        self.enc_operation_var = tk.StringVar(value="encrypt")
        
        operation_row = ttk.Frame(operation_frame)
        operation_row.pack(fill=tk.X)
        
        ttk.Radiobutton(
            operation_row,
            text="加密文件",
            variable=self.enc_operation_var,
            value="encrypt",
            command=self._update_enc_ui
        ).pack(side=tk.LEFT, padx=(0, 30))
        
        ttk.Radiobutton(
            operation_row,
            text="解密文件",
            variable=self.enc_operation_var,
            value="decrypt",
            command=self._update_enc_ui
        ).pack(side=tk.LEFT)
        
        output_frame = ttk.LabelFrame(tab_frame, text="输出设置", padding="8")
        output_frame.pack(fill=tk.X, pady=5, padx=8)
        
        output_row = ttk.Frame(output_frame)
        output_row.pack(fill=tk.X)
        
        ttk.Label(output_row, text="输出目录:").pack(side=tk.LEFT, padx=(0, 8))
        
        self.enc_output_path_var = tk.StringVar()
        self.enc_output_entry = ttk.Entry(output_row, textvariable=self.enc_output_path_var, width=50)
        self.enc_output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        output_browse_btn = ttk.Button(
            output_row, 
            text="浏览", 
            command=self._browse_enc_output,
            style='Browse.TButton'
        )
        output_browse_btn.pack(side=tk.LEFT)
        
        options_row = ttk.Frame(output_frame)
        options_row.pack(fill=tk.X, pady=(5, 0))
        
        self.enc_overwrite_var = tk.BooleanVar(value=False)
        overwrite_check = ttk.Checkbutton(
            options_row,
            text="覆盖已有文件",
            variable=self.enc_overwrite_var
        )
        overwrite_check.pack(side=tk.LEFT, anchor=tk.W)
        
        self.enc_process_btn = tk.Button(
            options_row,
            text="开始加密",
            command=self._start_enc_processing,
            font=('Microsoft YaHei UI', 10, 'bold'),
            bg='#4CAF50',
            fg='white',
            activebackground='#45a049',
            activeforeground='white',
            padx=20,
            pady=6,
            relief=tk.RAISED,
            cursor='hand2'
        )
        self.enc_process_btn.pack(side=tk.RIGHT, anchor=tk.E, padx=(15, 0))
        
        self._update_enc_ui()

    def _create_binary_tab(self):
        scroll_frame = ScrollableFrame(self.notebook)
        self.notebook.add(scroll_frame, text="二进制转换")
        
        tab_frame = scroll_frame.scrollable_frame
        
        file_frame = ttk.LabelFrame(tab_frame, text="文件选择", padding="8")
        file_frame.pack(fill=tk.X, pady=5, padx=8)
        
        file_row = ttk.Frame(file_frame)
        file_row.pack(fill=tk.X)
        
        ttk.Label(file_row, text="选择文件:").pack(side=tk.LEFT, padx=(0, 8))
        
        self.bin_file_path_var = tk.StringVar()
        self.bin_file_entry = ttk.Entry(file_row, textvariable=self.bin_file_path_var, width=50)
        self.bin_file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        browse_btn = ttk.Button(
            file_row, 
            text="浏览", 
            command=self._browse_bin_file,
            style='Browse.TButton'
        )
        browse_btn.pack(side=tk.LEFT)
        
        self.bin_file_info_label = ttk.Label(
            file_frame, 
            text="",
            style='Subtitle.TLabel',
            foreground='gray'
        )
        self.bin_file_info_label.pack(fill=tk.X, pady=(5, 0))
        
        operation_frame = ttk.LabelFrame(tab_frame, text="操作模式", padding="8")
        operation_frame.pack(fill=tk.X, pady=5, padx=8)
        
        self.bin_operation_var = tk.StringVar(value="to_binary")
        
        operation_row = ttk.Frame(operation_frame)
        operation_row.pack(fill=tk.X)
        
        ttk.Radiobutton(
            operation_row,
            text="转为二进制",
            variable=self.bin_operation_var,
            value="to_binary",
            command=self._update_bin_ui
        ).pack(side=tk.LEFT, padx=(0, 30))
        
        ttk.Radiobutton(
            operation_row,
            text="从二进制还原",
            variable=self.bin_operation_var,
            value="from_binary",
            command=self._update_bin_ui
        ).pack(side=tk.LEFT)
        
        info_label = ttk.Label(
            operation_frame,
            text="提示: 二进制转换不需要密钥，转换后的文件以文本形式存储二进制数据（如：01001000 01100101 ...）",
            style='Subtitle.TLabel',
            foreground='blue',
            wraplength=600
        )
        info_label.pack(fill=tk.X, pady=(5, 0))
        
        output_frame = ttk.LabelFrame(tab_frame, text="输出设置", padding="8")
        output_frame.pack(fill=tk.X, pady=5, padx=8)
        
        output_row = ttk.Frame(output_frame)
        output_row.pack(fill=tk.X)
        
        ttk.Label(output_row, text="输出目录:").pack(side=tk.LEFT, padx=(0, 8))
        
        self.bin_output_path_var = tk.StringVar()
        self.bin_output_entry = ttk.Entry(output_row, textvariable=self.bin_output_path_var, width=50)
        self.bin_output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        output_browse_btn = ttk.Button(
            output_row, 
            text="浏览", 
            command=self._browse_bin_output,
            style='Browse.TButton'
        )
        output_browse_btn.pack(side=tk.LEFT)
        
        options_row = ttk.Frame(output_frame)
        options_row.pack(fill=tk.X, pady=(5, 0))
        
        self.bin_overwrite_var = tk.BooleanVar(value=False)
        overwrite_check = ttk.Checkbutton(
            options_row,
            text="覆盖已有文件",
            variable=self.bin_overwrite_var
        )
        overwrite_check.pack(side=tk.LEFT, anchor=tk.W)
        
        self.bin_process_btn = tk.Button(
            options_row,
            text="开始转换",
            command=self._start_bin_processing,
            font=('Microsoft YaHei UI', 10, 'bold'),
            bg='#FF9800',
            fg='white',
            activebackground='#F57C00',
            activeforeground='white',
            padx=20,
            pady=6,
            relief=tk.RAISED,
            cursor='hand2'
        )
        self.bin_process_btn.pack(side=tk.RIGHT, anchor=tk.E, padx=(15, 0))
        
        self._update_bin_ui()

    def _create_steganography_tab(self):
        scroll_frame = ScrollableFrame(self.notebook)
        self.notebook.add(scroll_frame, text="伪装加密")
        
        tab_frame = scroll_frame.scrollable_frame
        
        source_frame = ttk.LabelFrame(tab_frame, text="源文件选择", padding="8")
        source_frame.pack(fill=tk.X, pady=5, padx=8)
        
        source_row = ttk.Frame(source_frame)
        source_row.pack(fill=tk.X)
        
        ttk.Label(source_row, text="待加密文件:").pack(side=tk.LEFT, padx=(0, 8))
        
        self.stego_source_path_var = tk.StringVar()
        self.stego_source_entry = ttk.Entry(source_row, textvariable=self.stego_source_path_var, width=45)
        self.stego_source_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        browse_btn = ttk.Button(
            source_row, 
            text="浏览", 
            command=self._browse_stego_source,
            style='Browse.TButton'
        )
        browse_btn.pack(side=tk.LEFT)
        
        self.stego_source_info_label = ttk.Label(
            source_frame, 
            text="",
            style='Subtitle.TLabel',
            foreground='gray'
        )
        self.stego_source_info_label.pack(fill=tk.X, pady=(5, 0))
        
        carrier_frame = ttk.LabelFrame(tab_frame, text="载体图片选择", padding="8")
        carrier_frame.pack(fill=tk.X, pady=5, padx=8)
        
        carrier_row = ttk.Frame(carrier_frame)
        carrier_row.pack(fill=tk.X)
        
        ttk.Label(carrier_row, text="载体图片:").pack(side=tk.LEFT, padx=(0, 8))
        
        self.stego_carrier_path_var = tk.StringVar()
        self.stego_carrier_entry = ttk.Entry(carrier_row, textvariable=self.stego_carrier_path_var, width=45)
        self.stego_carrier_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        browse_btn = ttk.Button(
            carrier_row, 
            text="浏览", 
            command=self._browse_stego_carrier,
            style='Browse.TButton'
        )
        browse_btn.pack(side=tk.LEFT)
        
        self.stego_carrier_info_label = ttk.Label(
            carrier_frame, 
            text="支持的图片格式: PNG, JPG, JPEG",
            style='Subtitle.TLabel',
            foreground='gray'
        )
        self.stego_carrier_info_label.pack(fill=tk.X, pady=(5, 0))
        
        key_frame = ttk.LabelFrame(tab_frame, text="密钥设置", padding="8")
        key_frame.pack(fill=tk.X, pady=5, padx=8)
        
        key_row = ttk.Frame(key_frame)
        key_row.pack(fill=tk.X)
        
        ttk.Label(key_row, text="密钥:").pack(side=tk.LEFT, padx=(0, 8))
        
        self.stego_key_var = tk.StringVar()
        self.stego_key_entry = ttk.Entry(key_row, textvariable=self.stego_key_var, show='*', width=40)
        self.stego_key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        self.stego_show_key_var = tk.BooleanVar(value=False)
        show_key_check = ttk.Checkbutton(
            key_row,
            text="显示密钥",
            variable=self.stego_show_key_var,
            command=self._toggle_stego_key_visibility
        )
        show_key_check.pack(side=tk.LEFT)
        
        confirm_key_row = ttk.Frame(key_frame)
        confirm_key_row.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(confirm_key_row, text="确认密钥:").pack(side=tk.LEFT, padx=(0, 8))
        
        self.stego_confirm_key_var = tk.StringVar()
        self.stego_confirm_key_entry = ttk.Entry(
            confirm_key_row, 
            textvariable=self.stego_confirm_key_var, 
            show='*', 
            width=40
        )
        self.stego_confirm_key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        operation_frame = ttk.LabelFrame(tab_frame, text="操作模式", padding="8")
        operation_frame.pack(fill=tk.X, pady=5, padx=8)
        
        self.stego_operation_var = tk.StringVar(value="steganography_encrypt")
        
        operation_row = ttk.Frame(operation_frame)
        operation_row.pack(fill=tk.X)
        
        ttk.Radiobutton(
            operation_row,
            text="伪装加密(文件嵌入图片)",
            variable=self.stego_operation_var,
            value="steganography_encrypt",
            command=self._update_stego_ui
        ).pack(side=tk.LEFT, padx=(0, 20))
        
        ttk.Radiobutton(
            operation_row,
            text="从图片解密",
            variable=self.stego_operation_var,
            value="steganography_decrypt",
            command=self._update_stego_ui
        ).pack(side=tk.LEFT)
        
        info_label = ttk.Label(
            operation_frame,
            text="提示: 伪装加密会将加密后的文件内容隐藏在图片中，生成的图片可以正常打开查看。",
            style='Subtitle.TLabel',
            foreground='blue',
            wraplength=600
        )
        info_label.pack(fill=tk.X, pady=(5, 0))
        
        output_frame = ttk.LabelFrame(tab_frame, text="输出设置", padding="8")
        output_frame.pack(fill=tk.X, pady=5, padx=8)
        
        output_row = ttk.Frame(output_frame)
        output_row.pack(fill=tk.X)
        
        ttk.Label(output_row, text="输出目录:").pack(side=tk.LEFT, padx=(0, 8))
        
        self.stego_output_path_var = tk.StringVar()
        self.stego_output_entry = ttk.Entry(output_row, textvariable=self.stego_output_path_var, width=50)
        self.stego_output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        
        output_browse_btn = ttk.Button(
            output_row, 
            text="浏览", 
            command=self._browse_stego_output,
            style='Browse.TButton'
        )
        output_browse_btn.pack(side=tk.LEFT)
        
        options_row = ttk.Frame(output_frame)
        options_row.pack(fill=tk.X, pady=(5, 0))
        
        self.stego_overwrite_var = tk.BooleanVar(value=False)
        overwrite_check = ttk.Checkbutton(
            options_row,
            text="覆盖已有文件",
            variable=self.stego_overwrite_var
        )
        overwrite_check.pack(side=tk.LEFT, anchor=tk.W)
        
        self.stego_process_btn = tk.Button(
            options_row,
            text="开始伪装加密",
            command=self._start_stego_processing,
            font=('Microsoft YaHei UI', 10, 'bold'),
            bg='#9C27B0',
            fg='white',
            activebackground='#7B1FA2',
            activeforeground='white',
            padx=20,
            pady=6,
            relief=tk.RAISED,
            cursor='hand2'
        )
        self.stego_process_btn.pack(side=tk.RIGHT, anchor=tk.E, padx=(15, 0))
        
        self._update_stego_ui()

    def _toggle_enc_key_visibility(self):
        if self.enc_show_key_var.get():
            self.enc_key_entry.config(show='')
            self.enc_confirm_key_entry.config(show='')
        else:
            self.enc_key_entry.config(show='*')
            self.enc_confirm_key_entry.config(show='*')

    def _toggle_stego_key_visibility(self):
        if self.stego_show_key_var.get():
            self.stego_key_entry.config(show='')
            self.stego_confirm_key_entry.config(show='')
        else:
            self.stego_key_entry.config(show='*')
            self.stego_confirm_key_entry.config(show='*')

    def _update_enc_ui(self):
        operation = self.enc_operation_var.get()
        if operation == "encrypt":
            self.enc_process_btn.config(text="开始加密", bg='#4CAF50', activebackground='#45a049')
        else:
            self.enc_process_btn.config(text="开始解密", bg='#2196F3', activebackground='#1976D2')

    def _update_bin_ui(self):
        operation = self.bin_operation_var.get()
        if operation == "to_binary":
            self.bin_process_btn.config(text="转为二进制", bg='#FF9800', activebackground='#F57C00')
        else:
            self.bin_process_btn.config(text="从二进制还原", bg='#FF5722', activebackground='#E64A19')

    def _update_stego_ui(self):
        operation = self.stego_operation_var.get()
        if operation == "steganography_encrypt":
            self.stego_process_btn.config(text="开始伪装加密", bg='#9C27B0', activebackground='#7B1FA2')
        else:
            self.stego_process_btn.config(text="从图片解密", bg='#00BCD4', activebackground='#0097A7')

    def _update_status_for_tab(self):
        current_tab = self.notebook.index(self.notebook.select())
        if current_tab == 0:
            self.status_label.config(text="就绪 - 加密/解密模式，请选择文件并输入密钥")
        elif current_tab == 1:
            self.status_label.config(text="就绪 - 二进制转换模式，无需密钥")
        elif current_tab == 2:
            self.status_label.config(text="就绪 - 伪装加密模式，请选择源文件和载体图片")

    def _get_filetypes(self, include_images: bool = False):
        base_types = [
            ("支持的文件", "*.txt;*.json;*.ini;*.cfg;*.conf;*.docx;*.doc;*.xlsx;*.xls"),
            ("文本文件", "*.txt;*.json;*.ini;*.cfg;*.conf"),
            ("Word文档", "*.docx;*.doc"),
            ("Excel文件", "*.xlsx;*.xls"),
            ("所有文件", "*.*")
        ]
        
        if include_images:
            image_types = [("图片文件", "*.png;*.jpg;*.jpeg;*.jpe;*.jif;*.jfif")]
            return image_types + base_types
        
        return base_types

    def _browse_enc_file(self):
        filetypes = self._get_filetypes(include_images=False)
        
        file_path = filedialog.askopenfilename(
            title="选择要加密/解密的文件",
            filetypes=filetypes
        )
        
        if file_path:
            self._handle_file_selection(file_path, 'enc')

    def _browse_bin_file(self):
        filetypes = self._get_filetypes(include_images=False)
        
        file_path = filedialog.askopenfilename(
            title="选择要转换的文件",
            filetypes=filetypes
        )
        
        if file_path:
            self._handle_file_selection(file_path, 'bin')

    def _browse_stego_source(self):
        filetypes = self._get_filetypes(include_images=False)
        
        file_path = filedialog.askopenfilename(
            title="选择要加密的源文件",
            filetypes=filetypes
        )
        
        if file_path:
            self._handle_file_selection(file_path, 'stego_source')

    def _browse_stego_carrier(self):
        filetypes = [
            ("图片文件", "*.png;*.jpg;*.jpeg;*.jpe;*.jif;*.jfif"),
            ("PNG文件", "*.png"),
            ("JPG文件", "*.jpg;*.jpeg;*.jpe;*.jif;*.jfif"),
            ("所有文件", "*.*")
        ]
        
        file_path = filedialog.askopenfilename(
            title="选择载体图片",
            filetypes=filetypes
        )
        
        if file_path:
            self._handle_file_selection(file_path, 'stego_carrier')

    def _handle_file_selection(self, file_path: str, mode: str):
        try:
            handler = self.file_handler_factory.get_handler(file_path)
            file_info = handler.get_file_info()
            
            info_text = f"文件名: {file_info['name']} | 大小: {file_info['size']} 字节 | 类型: {file_info['extension']}"
            
            default_output = os.path.dirname(file_path)
            
            if mode == 'enc':
                self.enc_file_path_var.set(file_path)
                self.enc_file_info_label.config(text=info_text)
                self.enc_output_path_var.set(default_output)
            elif mode == 'bin':
                self.bin_file_path_var.set(file_path)
                self.bin_file_info_label.config(text=info_text)
                self.bin_output_path_var.set(default_output)
            elif mode == 'stego_source':
                self.stego_source_path_var.set(file_path)
                self.stego_source_info_label.config(text=info_text)
                if not self.stego_output_path_var.get():
                    self.stego_output_path_var.set(default_output)
            elif mode == 'stego_carrier':
                self.stego_carrier_path_var.set(file_path)
                self.carrier_image_path = file_path
                carrier_info = f"载体图片: {os.path.basename(file_path)} | 大小: {os.path.getsize(file_path)} 字节"
                self.stego_carrier_info_label.config(text=carrier_info)
                
        except Exception as e:
            messagebox.showerror("错误", f"无法加载文件: {str(e)}")

    def _browse_enc_output(self):
        self._browse_output_directory(self.enc_output_path_var)

    def _browse_bin_output(self):
        self._browse_output_directory(self.bin_output_path_var)

    def _browse_stego_output(self):
        self._browse_output_directory(self.stego_output_path_var)

    def _browse_output_directory(self, path_var: tk.StringVar):
        output_dir = filedialog.askdirectory(
            title="选择输出目录"
        )
        
        if output_dir:
            path_var.set(output_dir)

    def _validate_enc_inputs(self) -> bool:
        file_path = self.enc_file_path_var.get().strip()
        if not file_path or not os.path.exists(file_path):
            messagebox.showerror("错误", "请选择一个有效的文件")
            return False
        
        key = self.enc_key_var.get().strip()
        if not key:
            messagebox.showerror("错误", "请输入密钥")
            return False
        
        confirm_key = self.enc_confirm_key_var.get().strip()
        if key != confirm_key:
            messagebox.showerror("错误", "两次输入的密钥不一致")
            return False
        
        output_dir = self.enc_output_path_var.get().strip()
        if not output_dir or not os.path.exists(output_dir):
            messagebox.showerror("错误", "请选择有效的输出目录")
            return False
        
        return True

    def _validate_bin_inputs(self) -> bool:
        file_path = self.bin_file_path_var.get().strip()
        if not file_path or not os.path.exists(file_path):
            messagebox.showerror("错误", "请选择一个有效的文件")
            return False
        
        output_dir = self.bin_output_path_var.get().strip()
        if not output_dir or not os.path.exists(output_dir):
            messagebox.showerror("错误", "请选择有效的输出目录")
            return False
        
        return True

    def _validate_stego_inputs(self) -> bool:
        operation = self.stego_operation_var.get()
        
        if operation == "steganography_encrypt":
            source_path = self.stego_source_path_var.get().strip()
            if not source_path or not os.path.exists(source_path):
                messagebox.showerror("错误", "请选择一个有效的源文件")
                return False
            
            carrier_path = self.stego_carrier_path_var.get().strip()
            if not carrier_path or not os.path.exists(carrier_path):
                messagebox.showerror("错误", "请选择一个有效的载体图片")
                return False
            
            key = self.stego_key_var.get().strip()
            if not key:
                messagebox.showerror("错误", "请输入密钥")
                return False
            
            confirm_key = self.stego_confirm_key_var.get().strip()
            if key != confirm_key:
                messagebox.showerror("错误", "两次输入的密钥不一致")
                return False
        else:
            carrier_path = self.stego_carrier_path_var.get().strip()
            if not carrier_path or not os.path.exists(carrier_path):
                messagebox.showerror("错误", "请选择一个包含隐藏数据的图片")
                return False
            
            key = self.stego_key_var.get().strip()
            if not key:
                messagebox.showerror("错误", "请输入密钥")
                return False
        
        output_dir = self.stego_output_path_var.get().strip()
        if not output_dir or not os.path.exists(output_dir):
            messagebox.showerror("错误", "请选择有效的输出目录")
            return False
        
        return True

    def _start_enc_processing(self):
        if self.is_processing:
            return
        
        if not self._validate_enc_inputs():
            return
        
        self.is_processing = True
        self.enc_process_btn.config(state=tk.DISABLED, bg='#cccccc', activebackground='#cccccc')
        self.progress_var.set(0)
        
        operation = self.enc_operation_var.get()
        file_path = self.enc_file_path_var.get().strip()
        key = self.enc_key_var.get().strip()
        output_dir = self.enc_output_path_var.get().strip()
        overwrite = self.enc_overwrite_var.get()
        
        thread = threading.Thread(
            target=self._process_enc_file,
            args=(operation, file_path, key, output_dir, overwrite),
            daemon=True
        )
        thread.start()
        
        self.root.after(100, self._check_thread_status, thread)

    def _start_bin_processing(self):
        if self.is_processing:
            return
        
        if not self._validate_bin_inputs():
            return
        
        self.is_processing = True
        self.bin_process_btn.config(state=tk.DISABLED, bg='#cccccc', activebackground='#cccccc')
        self.progress_var.set(0)
        
        operation = self.bin_operation_var.get()
        file_path = self.bin_file_path_var.get().strip()
        output_dir = self.bin_output_path_var.get().strip()
        overwrite = self.bin_overwrite_var.get()
        
        thread = threading.Thread(
            target=self._process_bin_file,
            args=(operation, file_path, output_dir, overwrite),
            daemon=True
        )
        thread.start()
        
        self.root.after(100, self._check_thread_status, thread)

    def _start_stego_processing(self):
        if self.is_processing:
            return
        
        if not self._validate_stego_inputs():
            return
        
        self.is_processing = True
        self.stego_process_btn.config(state=tk.DISABLED, bg='#cccccc', activebackground='#cccccc')
        self.progress_var.set(0)
        
        operation = self.stego_operation_var.get()
        source_path = self.stego_source_path_var.get().strip()
        carrier_path = self.stego_carrier_path_var.get().strip()
        key = self.stego_key_var.get().strip()
        output_dir = self.stego_output_path_var.get().strip()
        overwrite = self.stego_overwrite_var.get()
        
        thread = threading.Thread(
            target=self._process_stego_file,
            args=(operation, source_path, carrier_path, key, output_dir, overwrite),
            daemon=True
        )
        thread.start()
        
        self.root.after(100, self._check_thread_status, thread)

    def _process_enc_file(self, operation: str, file_path: str, key: str, output_dir: str, overwrite: bool):
        try:
            self._update_status("读取文件内容...")
            self._update_progress(10)
            
            handler = self.file_handler_factory.get_handler(file_path)
            original_content = handler.get_content()
            
            self._update_status("处理中...")
            self._update_progress(30)
            
            if operation == "encrypt":
                processed_content = self.encrypt_func(original_content, key)
                suffix = "_encrypted"
                action = "加密"
            else:
                processed_content = self.decrypt_func(original_content, key)
                suffix = "_decrypted"
                action = "解密"
            
            self._update_status("写入输出文件...")
            self._update_progress(70)
            
            original_name = os.path.basename(file_path)
            name_without_ext, ext = os.path.splitext(original_name)
            new_name = f"{name_without_ext}{suffix}{ext}"
            output_path = os.path.join(output_dir, new_name)
            
            if os.path.exists(output_path) and not overwrite:
                raise FileExistsError(f"输出文件已存在: {output_path}")
            
            handler.set_content(processed_content)
            self._write_handler_content(handler, processed_content, output_path)
            
            self._update_progress(100)
            self._update_status(f"{action}完成！文件已保存至: {output_path}")
            
            self.root.after(0, lambda: messagebox.showinfo(
                "成功",
                f"{action}完成！\n输出文件: {output_path}"
            ))
            
        except FileExistsError as e:
            error_msg = str(e)
            self._update_status(f"错误: {error_msg}")
            self.root.after(0, lambda: messagebox.showerror("错误", error_msg))
            
        except Exception as e:
            error_msg = str(e)
            self._update_status(f"处理失败: {error_msg}")
            self.root.after(0, lambda: messagebox.showerror("错误", f"处理过程中发生错误:\n{error_msg}"))
            
        finally:
            self.is_processing = False
            self.root.after(0, self._reset_enc_button)

    def _process_bin_file(self, operation: str, file_path: str, output_dir: str, overwrite: bool):
        try:
            self._update_status("读取文件内容...")
            self._update_progress(10)
            
            if operation == "to_binary":
                with open(file_path, 'rb') as f:
                    raw_data = f.read()
                
                self._update_status("转换为二进制...")
                self._update_progress(40)
                
                binary_content = self.to_binary_func(raw_data)
                
                self._update_status("写入输出文件...")
                self._update_progress(70)
                
                original_name = os.path.basename(file_path)
                name_without_ext, ext = os.path.splitext(original_name)
                new_name = f"{name_without_ext}_binary.txt"
                output_path = os.path.join(output_dir, new_name)
                
                if os.path.exists(output_path) and not overwrite:
                    raise FileExistsError(f"输出文件已存在: {output_path}")
                
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(binary_content)
                
                action = "二进制转换"
                
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    binary_content = f.read()
                
                self._update_status("从二进制还原...")
                self._update_progress(40)
                
                restored_data = self.from_binary_func(binary_content)
                
                self._update_status("写入输出文件...")
                self._update_progress(70)
                
                original_name = os.path.basename(file_path)
                name_without_ext = original_name.replace('_binary', '')
                if name_without_ext.endswith('.txt'):
                    name_without_ext = name_without_ext[:-4]
                new_name = f"{name_without_ext}_restored.bin"
                output_path = os.path.join(output_dir, new_name)
                
                if os.path.exists(output_path) and not overwrite:
                    raise FileExistsError(f"输出文件已存在: {output_path}")
                
                with open(output_path, 'wb') as f:
                    f.write(restored_data)
                
                action = "二进制还原"
            
            self._update_progress(100)
            self._update_status(f"{action}完成！文件已保存至: {output_path}")
            
            self.root.after(0, lambda: messagebox.showinfo(
                "成功",
                f"{action}完成！\n输出文件: {output_path}"
            ))
            
        except FileExistsError as e:
            error_msg = str(e)
            self._update_status(f"错误: {error_msg}")
            self.root.after(0, lambda: messagebox.showerror("错误", error_msg))
            
        except Exception as e:
            error_msg = str(e)
            self._update_status(f"处理失败: {error_msg}")
            self.root.after(0, lambda: messagebox.showerror("错误", f"处理过程中发生错误:\n{error_msg}"))
            
        finally:
            self.is_processing = False
            self.root.after(0, self._reset_bin_button)

    def _process_stego_file(self, operation: str, source_path: str, carrier_path: str, 
                             key: str, output_dir: str, overwrite: bool):
        try:
            from src.core.encryption import Steganography, AdvancedEncryption
            
            if operation == "steganography_encrypt":
                self._update_status("读取源文件...")
                self._update_progress(10)
                
                with open(source_path, 'rb') as f:
                    source_data = f.read()
                
                self._update_status("加密源文件...")
                self._update_progress(30)
                
                cipher = AdvancedEncryption(key)
                encrypted_data = cipher.encrypt_bytes(source_data)
                
                original_name = os.path.basename(source_path)
                name_bytes = original_name.encode('utf-8')
                name_length = len(name_bytes)
                
                secret_package = struct.pack('>I', name_length) + name_bytes + encrypted_data
                
                self._update_status("读取载体图片...")
                self._update_progress(50)
                
                with open(carrier_path, 'rb') as f:
                    carrier_data = f.read()
                
                self._update_status("将加密数据嵌入图片...")
                self._update_progress(70)
                
                stego_data = Steganography.embed_into_image(carrier_data, secret_package)
                
                self._update_status("写入输出文件...")
                self._update_progress(85)
                
                carrier_name = os.path.basename(carrier_path)
                name_without_ext, ext = os.path.splitext(carrier_name)
                new_name = f"{name_without_ext}_stego{ext}"
                output_path = os.path.join(output_dir, new_name)
                
                if os.path.exists(output_path) and not overwrite:
                    raise FileExistsError(f"输出文件已存在: {output_path}")
                
                with open(output_path, 'wb') as f:
                    f.write(stego_data)
                
                action = "伪装加密"
                
            else:
                self._update_status("读取图片...")
                self._update_progress(10)
                
                with open(carrier_path, 'rb') as f:
                    carrier_data = f.read()
                
                self._update_status("从图片提取隐藏数据...")
                self._update_progress(30)
                
                secret_package = Steganography.extract_from_image(carrier_data)
                
                if not secret_package:
                    raise ValueError("图片中未找到隐藏数据")
                
                self._update_status("解密提取的数据...")
                self._update_progress(50)
                
                name_length = struct.unpack('>I', secret_package[:4])[0]
                original_name = secret_package[4:4+name_length].decode('utf-8')
                encrypted_data = secret_package[4+name_length:]
                
                cipher = AdvancedEncryption(key)
                decrypted_data = cipher.decrypt_bytes(encrypted_data)
                
                self._update_status("写入输出文件...")
                self._update_progress(70)
                
                name_without_ext, ext = os.path.splitext(original_name)
                new_name = f"{name_without_ext}_stego_decrypted{ext}"
                output_path = os.path.join(output_dir, new_name)
                
                if os.path.exists(output_path) and not overwrite:
                    raise FileExistsError(f"输出文件已存在: {output_path}")
                
                with open(output_path, 'wb') as f:
                    f.write(decrypted_data)
                
                action = "从图片解密"
            
            self._update_progress(100)
            self._update_status(f"{action}完成！文件已保存至: {output_path}")
            
            self.root.after(0, lambda: messagebox.showinfo(
                "成功",
                f"{action}完成！\n输出文件: {output_path}"
            ))
            
        except FileExistsError as e:
            error_msg = str(e)
            self._update_status(f"错误: {error_msg}")
            self.root.after(0, lambda: messagebox.showerror("错误", error_msg))
            
        except Exception as e:
            error_msg = str(e)
            self._update_status(f"处理失败: {error_msg}")
            self.root.after(0, lambda: messagebox.showerror("错误", f"处理过程中发生错误:\n{error_msg}"))
            
        finally:
            self.is_processing = False
            self.root.after(0, self._reset_stego_button)

    def _write_handler_content(self, handler, content, output_path):
        if hasattr(handler, '_document'):
            handler.write(handler._document, output_path)
        elif hasattr(handler, '_workbook'):
            handler.write(handler._workbook, output_path)
        elif hasattr(handler, '_config'):
            handler.write(handler._config, output_path)
        elif hasattr(handler, '_data'):
            handler.write(handler._data, output_path)
        else:
            handler.write(content, output_path)

    def _reset_enc_button(self):
        operation = self.enc_operation_var.get()
        if operation == "encrypt":
            self.enc_process_btn.config(state=tk.NORMAL, bg='#4CAF50', activebackground='#45a049')
        else:
            self.enc_process_btn.config(state=tk.NORMAL, bg='#2196F3', activebackground='#1976D2')

    def _reset_bin_button(self):
        operation = self.bin_operation_var.get()
        if operation == "to_binary":
            self.bin_process_btn.config(state=tk.NORMAL, bg='#FF9800', activebackground='#F57C00')
        else:
            self.bin_process_btn.config(state=tk.NORMAL, bg='#FF5722', activebackground='#E64A19')

    def _reset_stego_button(self):
        operation = self.stego_operation_var.get()
        if operation == "steganography_encrypt":
            self.stego_process_btn.config(state=tk.NORMAL, bg='#9C27B0', activebackground='#7B1FA2')
        else:
            self.stego_process_btn.config(state=tk.NORMAL, bg='#00BCD4', activebackground='#0097A7')

    def _update_status(self, message: str):
        self.root.after(0, lambda: self.status_label.config(text=message))

    def _update_progress(self, value: int):
        self.root.after(0, lambda: self.progress_var.set(value))

    def _check_thread_status(self, thread: threading.Thread):
        if thread.is_alive():
            self.root.after(100, self._check_thread_status, thread)

    def run(self):
        self.root.mainloop()
