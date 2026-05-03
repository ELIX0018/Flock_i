import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional
import threading


class MainWindow:
    def __init__(self, encrypt_func, decrypt_func, file_handler_factory):
        self.encrypt_func = encrypt_func
        self.decrypt_func = decrypt_func
        self.file_handler_factory = file_handler_factory
        
        self.root = tk.Tk()
        self.root.title("文件内容混淆与加密工具")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        self.current_file_path: Optional[str] = None
        self.current_handler = None
        self.is_processing = False
        
        self._setup_styles()
        self._setup_ui()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Title.TLabel', font=('Microsoft YaHei UI', 14, 'bold'))
        style.configure('Subtitle.TLabel', font=('Microsoft YaHei UI', 10))
        
        style.configure('Action.TButton', 
                       font=('Microsoft YaHei UI', 12, 'bold'),
                       padding=15,
                       background='#4CAF50',
                       foreground='white')
        style.map('Action.TButton',
                 background=[('active', '#45a049'), ('disabled', '#cccccc')],
                 foreground=[('disabled', '#999999')])
        
        style.configure('Browse.TButton', font=('Microsoft YaHei UI', 9), padding=5)

    def _setup_ui(self):
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_label = ttk.Label(
            main_frame, 
            text="文件内容混淆与加密工具",
            style='Title.TLabel'
        )
        title_label.pack(pady=(0, 20))
        
        file_frame = ttk.LabelFrame(main_frame, text="文件选择", padding="10")
        file_frame.pack(fill=tk.X, pady=10)
        
        file_row = ttk.Frame(file_frame)
        file_row.pack(fill=tk.X)
        
        ttk.Label(file_row, text="选择文件:").pack(side=tk.LEFT, padx=(0, 10))
        
        self.file_path_var = tk.StringVar()
        self.file_entry = ttk.Entry(file_row, textvariable=self.file_path_var, width=50)
        self.file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        browse_btn = ttk.Button(
            file_row, 
            text="浏览", 
            command=self._browse_file,
            style='Browse.TButton'
        )
        browse_btn.pack(side=tk.LEFT)
        
        self.file_info_label = ttk.Label(
            file_frame, 
            text="",
            style='Subtitle.TLabel',
            foreground='gray'
        )
        self.file_info_label.pack(fill=tk.X, pady=(10, 0))
        
        key_frame = ttk.LabelFrame(main_frame, text="密钥设置", padding="10")
        key_frame.pack(fill=tk.X, pady=10)
        
        key_row = ttk.Frame(key_frame)
        key_row.pack(fill=tk.X)
        
        ttk.Label(key_row, text="密钥:").pack(side=tk.LEFT, padx=(0, 10))
        
        self.key_var = tk.StringVar()
        self.key_entry = ttk.Entry(key_row, textvariable=self.key_var, show='*', width=40)
        self.key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        self.show_key_var = tk.BooleanVar(value=False)
        show_key_check = ttk.Checkbutton(
            key_row,
            text="显示密钥",
            variable=self.show_key_var,
            command=self._toggle_key_visibility
        )
        show_key_check.pack(side=tk.LEFT)
        
        self.confirm_key_var = tk.StringVar()
        confirm_key_row = ttk.Frame(key_frame)
        confirm_key_row.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Label(confirm_key_row, text="确认密钥:").pack(side=tk.LEFT, padx=(0, 10))
        
        self.confirm_key_entry = ttk.Entry(
            confirm_key_row, 
            textvariable=self.confirm_key_var, 
            show='*', 
            width=40
        )
        self.confirm_key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        operation_frame = ttk.LabelFrame(main_frame, text="操作模式", padding="10")
        operation_frame.pack(fill=tk.X, pady=10)
        
        self.operation_var = tk.StringVar(value="encrypt")
        
        operation_row = ttk.Frame(operation_frame)
        operation_row.pack(fill=tk.X)
        
        ttk.Radiobutton(
            operation_row,
            text="加密文件",
            variable=self.operation_var,
            value="encrypt",
            command=self._update_ui_for_operation
        ).pack(side=tk.LEFT, padx=(0, 30))
        
        ttk.Radiobutton(
            operation_row,
            text="解密文件",
            variable=self.operation_var,
            value="decrypt",
            command=self._update_ui_for_operation
        ).pack(side=tk.LEFT)
        
        output_frame = ttk.LabelFrame(main_frame, text="输出设置", padding="10")
        output_frame.pack(fill=tk.X, pady=10)
        
        output_row = ttk.Frame(output_frame)
        output_row.pack(fill=tk.X)
        
        ttk.Label(output_row, text="输出目录:").pack(side=tk.LEFT, padx=(0, 10))
        
        self.output_path_var = tk.StringVar()
        self.output_entry = ttk.Entry(output_row, textvariable=self.output_path_var, width=50)
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        output_browse_btn = ttk.Button(
            output_row, 
            text="浏览", 
            command=self._browse_output,
            style='Browse.TButton'
        )
        output_browse_btn.pack(side=tk.LEFT)
        
        options_row = ttk.Frame(output_frame)
        options_row.pack(fill=tk.X, pady=(10, 0))
        
        self.overwrite_var = tk.BooleanVar(value=False)
        overwrite_check = ttk.Checkbutton(
            options_row,
            text="覆盖已有文件",
            variable=self.overwrite_var
        )
        overwrite_check.pack(side=tk.LEFT, anchor=tk.W)
        
        self.process_btn = tk.Button(
            options_row,
            text="开始加密",
            command=self._start_processing,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg='#4CAF50',
            fg='white',
            activebackground='#45a049',
            activeforeground='white',
            padx=25,
            pady=8,
            relief=tk.RAISED,
            cursor='hand2'
        )
        self.process_btn.pack(side=tk.RIGHT, anchor=tk.E, padx=(20, 0))
        
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=20)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100,
            mode='determinate'
        )
        self.progress_bar.pack(fill=tk.X, padx=50)
        
        self.status_label = ttk.Label(
            main_frame,
            text="就绪 - 请选择文件并输入密钥",
            style='Subtitle.TLabel',
            foreground='gray',
            anchor='center'
        )
        self.status_label.pack(fill=tk.X, pady=(5, 0))
        
        self._update_ui_for_operation()

    def _toggle_key_visibility(self):
        if self.show_key_var.get():
            self.key_entry.config(show='')
            self.confirm_key_entry.config(show='')
        else:
            self.key_entry.config(show='*')
            self.confirm_key_entry.config(show='*')

    def _update_ui_for_operation(self):
        operation = self.operation_var.get()
        if operation == "encrypt":
            self.process_btn.config(text="开始加密", bg='#4CAF50', activebackground='#45a049')
            self.status_label.config(text="就绪 - 加密模式，请选择文件并输入密钥")
        else:
            self.process_btn.config(text="开始解密", bg='#2196F3', activebackground='#1976D2')
            self.status_label.config(text="就绪 - 解密模式，请选择已加密文件并输入密钥")

    def _browse_file(self):
        filetypes = [
            ("支持的文件", "*.txt;*.json;*.ini;*.cfg;*.conf;*.docx;*.doc;*.xlsx;*.xls"),
            ("文本文件", "*.txt;*.json;*.ini;*.cfg;*.conf"),
            ("Word文档", "*.docx;*.doc"),
            ("Excel文件", "*.xlsx;*.xls"),
            ("所有文件", "*.*")
        ]
        
        file_path = filedialog.askopenfilename(
            title="选择要处理的文件",
            filetypes=filetypes
        )
        
        if file_path:
            self.current_file_path = file_path
            self.file_path_var.set(file_path)
            
            try:
                self.current_handler = self.file_handler_factory.get_handler(file_path)
                file_info = self.current_handler.get_file_info()
                
                info_text = f"文件名: {file_info['name']} | 大小: {file_info['size']} 字节 | 类型: {file_info['extension']}"
                self.file_info_label.config(text=info_text)
                
                default_output = os.path.dirname(file_path)
                self.output_path_var.set(default_output)
                
            except Exception as e:
                messagebox.showerror("错误", f"无法加载文件: {str(e)}")

    def _browse_output(self):
        output_dir = filedialog.askdirectory(
            title="选择输出目录"
        )
        
        if output_dir:
            self.output_path_var.set(output_dir)

    def _validate_inputs(self) -> bool:
        if not self.current_file_path or not os.path.exists(self.current_file_path):
            messagebox.showerror("错误", "请选择一个有效的文件")
            return False
        
        key = self.key_var.get().strip()
        if not key:
            messagebox.showerror("错误", "请输入密钥")
            return False
        
        confirm_key = self.confirm_key_var.get().strip()
        if key != confirm_key:
            messagebox.showerror("错误", "两次输入的密钥不一致")
            return False
        
        output_dir = self.output_path_var.get().strip()
        if not output_dir or not os.path.exists(output_dir):
            messagebox.showerror("错误", "请选择有效的输出目录")
            return False
        
        return True

    def _start_processing(self):
        if self.is_processing:
            return
        
        if not self._validate_inputs():
            return
        
        self.is_processing = True
        self.process_btn.config(state=tk.DISABLED, bg='#cccccc', activebackground='#cccccc')
        self.progress_var.set(0)
        
        operation = self.operation_var.get()
        key = self.key_var.get().strip()
        
        thread = threading.Thread(
            target=self._process_file,
            args=(operation, key),
            daemon=True
        )
        thread.start()
        
        self.root.after(100, self._check_thread_status, thread)

    def _process_file(self, operation: str, key: str):
        try:
            self._update_status("读取文件内容...")
            self._update_progress(10)
            
            original_content = self.current_handler.get_content()
            
            self._update_status("处理中...")
            self._update_progress(30)
            
            if operation == "encrypt":
                processed_content = self.encrypt_func(original_content, key)
                suffix = "_encrypted"
            else:
                processed_content = self.decrypt_func(original_content, key)
                suffix = "_decrypted"
            
            self._update_status("写入输出文件...")
            self._update_progress(70)
            
            original_name = os.path.basename(self.current_file_path)
            name_without_ext, ext = os.path.splitext(original_name)
            new_name = f"{name_without_ext}{suffix}{ext}"
            output_path = os.path.join(self.output_path_var.get().strip(), new_name)
            
            if os.path.exists(output_path) and not self.overwrite_var.get():
                raise FileExistsError(f"输出文件已存在: {output_path}")
            
            self.current_handler.set_content(processed_content)
            
            if hasattr(self.current_handler, '_document'):
                self.current_handler.write(self.current_handler._document, output_path)
            elif hasattr(self.current_handler, '_workbook'):
                self.current_handler.write(self.current_handler._workbook, output_path)
            elif hasattr(self.current_handler, '_config'):
                self.current_handler.write(self.current_handler._config, output_path)
            elif hasattr(self.current_handler, '_data'):
                self.current_handler.write(self.current_handler._data, output_path)
            else:
                self.current_handler.write(processed_content, output_path)
            
            self._update_progress(100)
            
            action = "加密" if operation == "encrypt" else "解密"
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
            operation = self.operation_var.get()
            if operation == "encrypt":
                self.root.after(0, lambda: self.process_btn.config(
                    state=tk.NORMAL, bg='#4CAF50', activebackground='#45a049'
                ))
            else:
                self.root.after(0, lambda: self.process_btn.config(
                    state=tk.NORMAL, bg='#2196F3', activebackground='#1976D2'
                ))

    def _update_status(self, message: str):
        self.root.after(0, lambda: self.status_label.config(text=message))

    def _update_progress(self, value: int):
        self.root.after(0, lambda: self.progress_var.set(value))

    def _check_thread_status(self, thread: threading.Thread):
        if thread.is_alive():
            self.root.after(100, self._check_thread_status, thread)

    def run(self):
        self.root.mainloop()
