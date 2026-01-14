import tkinter as tk
from tkinter import filedialog, messagebox
import pdfplumber
import fitz  # PyMuPDF
from PIL import Image, ImageTk
import json
import os
import glob

class CircuitFactoryV3:
    def __init__(self, root):
        self.root = root
        self.root.title("汽研院 - 电路图")
        self.root.geometry("1400x950")

        # --- 配置 ---
        self.output_dir = "dataset_rohm_final"
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

        self.pdf_files = []
        self.current_file_idx = -1
        self.current_pdf_path = ""

        self.doc_fitz = None       # 负责画图 (PyMuPDF)
        self.doc_plumber = None    # 负责文字 (pdfplumber)
        
        # --- UI 状态 ---
        self.tk_image = None
        self.rect_start = None
        self.rect_id = None
        self.zoom_level = 2.0      # 预览清晰度倍数 (2.0 = 144 DPI)

        self._init_ui()
        self.root.after(100, self.select_folder)

    def _init_ui(self):
        # 顶部栏
        top = tk.Frame(self.root, bg="#263238", pady=10)
        top.pack(side=tk.TOP, fill=tk.X)

        self.lbl_info = tk.Label(top, text="等待加载...", font=("微软雅黑", 12, "bold"), bg="#263238", fg="#ECEFF1")
        self.lbl_info.pack(side=tk.LEFT, padx=20)

        btn_style = {'side': tk.RIGHT, 'padx': 10, 'pady': 5}
        tk.Button(top, text="下一个文件 (Next) >", command=self.next_file, bg="#00E676", font=("Arial", 11, "bold"), width=18).pack(**btn_style)
        tk.Button(top, text="💾 保存选区 (Enter)", command=self.save_selection, bg="#29B6F6", font=("Arial", 11, "bold")).pack(**btn_style)
        tk.Button(top, text="< 上一个", command=self.prev_file, bg="#B0BEC5").pack(**btn_style)

        # 底部栏
        self.status_var = tk.StringVar(value="准备就绪")
        tk.Label(self.root, textvariable=self.status_var, bg="#37474F", fg="white", anchor="w").pack(side=tk.BOTTOM, fill=tk.X)

        # 画布
        frame = tk.Frame(self.root, bg="#546E7A")
        frame.pack(fill=tk.BOTH, expand=True)
        
        v_bar = tk.Scrollbar(frame, orient=tk.VERTICAL)
        h_bar = tk.Scrollbar(frame, orient=tk.HORIZONTAL)
        self.canvas = tk.Canvas(frame, bg="#78909C", highlightthickness=0,
                                yscrollcommand=v_bar.set, xscrollcommand=h_bar.set, cursor="tcross")
        
        v_bar.config(command=self.canvas.yview)
        h_bar.config(command=self.canvas.xview)
        v_bar.pack(side=tk.RIGHT, fill=tk.Y)
        h_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 绑定
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.canvas.bind("<Button-3>", self.clear_selection)
        self.root.bind('<Return>', lambda event: self.save_selection()) # 绑定回车键保存

    def select_folder(self):
        folder = filedialog.askdirectory()
        if not folder: return
        self.pdf_files = sorted(glob.glob(os.path.join(folder, "*.pdf")))
        if not self.pdf_files:
            messagebox.showerror("错误", "该文件夹无 PDF！")
            return
        self.current_file_idx = -1
        self.next_file()

    def load_current_file(self):
        path = self.pdf_files[self.current_file_idx]
        self.current_pdf_path = path
        filename = os.path.basename(path)
        
        self.lbl_info.config(text=f"[{self.current_file_idx + 1}/{len(self.pdf_files)}] {filename}")
        self.status_var.set(f"正在渲染: {filename}...")
        self.root.update()

        try:
            # 关闭旧句柄
            if self.doc_fitz: self.doc_fitz.close()
            if self.doc_plumber: self.doc_plumber.close()
            
            # 用 PyMuPDF 加载并渲染预览图
            self.doc_fitz = fitz.open(path)
            page = self.doc_fitz[0] # 首页
            
            # 使用 Matrix 提升预览清晰度 (zoom=2.0 相当于 144 DPI)
            mat = fitz.Matrix(self.zoom_level, self.zoom_level)
            pix = page.get_pixmap(matrix=mat, alpha=False) # alpha=False 强制RGB，避免颜色报错
            
            # 转换 PyMuPDF 图像数据给 Tkinter
            img_data = pix.tobytes("ppm")
            self.tk_image = ImageTk.PhotoImage(data=img_data)
            
            # 重置画布
            self.canvas.delete("all")
            self.rect_start = None
            self.rect_id = None
            
            self.canvas.config(scrollregion=(0, 0, pix.width, pix.height))
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.tk_image)
            
            self.status_var.set(f"渲染完成。当前预览缩放: {self.zoom_level}x")
            
        except Exception as e:
            messagebox.showerror("渲染失败", f"PyMuPDF 无法渲染此文件:\n{e}")

    def next_file(self):
        if self.current_file_idx < len(self.pdf_files) - 1:
            self.current_file_idx += 1
            self.load_current_file()
        else:
            messagebox.showinfo("完成", "已经是最后一个文件了")

    def prev_file(self):
        if self.current_file_idx > 0:
            self.current_file_idx -= 1
            self.load_current_file()

    # --- 鼠标逻辑 (保持不变) ---
    def on_mouse_down(self, event):
        cx, cy = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        self.rect_start = (cx, cy)
        if self.rect_id: self.canvas.delete(self.rect_id)
        self.rect_id = self.canvas.create_rectangle(cx, cy, cx, cy, outline="#FF1744", width=2, dash=(4, 4))

    def on_mouse_drag(self, event):
        if not self.rect_start: return
        cx, cy = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        self.canvas.coords(self.rect_id, self.rect_start[0], self.rect_start[1], cx, cy)

    def on_mouse_up(self, event):
        if not self.rect_start: return
        cx, cy = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        self.rect_end = (cx, cy)
        self.canvas.itemconfig(self.rect_id, dash=(), width=3, outline="#00E676")

    def clear_selection(self, event):
        if self.rect_id: self.canvas.delete(self.rect_id)
        self.rect_start = None

    # --- 核心改进：保存逻辑 ---
    def save_selection(self):
        if not self.rect_start or not self.rect_end:
            messagebox.showwarning("提示", "请先框选！")
            return

        # 1. 获取画布上的坐标 (这是基于 zoom_level 放大后的像素坐标)
        x1, y1 = self.rect_start
        x2, y2 = self.rect_end
        x_min, x_max = min(x1, x2), max(x1, x2)
        y_min, y_max = min(y1, y2), max(y1, y2)
        
        # 2. 还原回 PDF 的原始坐标 (Points)
        # 因为预览时我们放大了 self.zoom_level 倍
        pdf_x0 = x_min / self.zoom_level
        pdf_y0 = y_min / self.zoom_level
        pdf_x1 = x_max / self.zoom_level
        pdf_y1 = y_max / self.zoom_level
        
        pdf_bbox = (pdf_x0, pdf_y0, pdf_x1, pdf_y1)
        filename_base = os.path.splitext(os.path.basename(self.current_pdf_path))[0] + "_Page1"

        try:
            # --- A. 用 PyMuPDF 导出超清图片 (300 DPI) ---
            # 解决"颜色报错"和"图片模糊"的关键！
            page_fitz = self.doc_fitz[0]
            
            # 设置裁剪框
            rect = fitz.Rect(pdf_x0, pdf_y0, pdf_x1, pdf_y1)
            # PyMuPDF 的 crop 是软裁剪，设置 cropbox 即可
            page_fitz.set_cropbox(rect)
            
            # 300 DPI 对应的缩放倍率 (PDF默认72 DPI)
            zoom_300 = 300 / 72
            mat_300 = fitz.Matrix(zoom_300, zoom_300)
            
            # 渲染裁剪后的区域
            pix = page_fitz.get_pixmap(matrix=mat_300, alpha=False)
            png_path = os.path.join(self.output_dir, f"{filename_base}.png")
            pix.save(png_path)
            
            # --- B. 用 pdfplumber 提取文字坐标 ---
            # 我们只用它来做数学题，不让它处理图像，所以不会报错
            self.doc_plumber = pdfplumber.open(self.current_pdf_path)
            page_plumber = self.doc_plumber.pages[0]
            
            # 使用 crop 进行矢量过滤
            cropped_plumber = page_plumber.within_bbox(pdf_bbox)
            words = cropped_plumber.extract_words()
            
            # --- C. 构建 JSON ---
            json_data = {
                "image": f"{filename_base}.png",
                "width": pix.width,   # 300 DPI 下的宽度
                "height": pix.height, # 300 DPI 下的高度
                "annotations": []
            }
            
            for w in words:
                # 坐标变换：(绝对坐标 - 裁剪原点) * 缩放比
                rel_x0 = (w['x0'] - pdf_bbox[0]) * zoom_300
                rel_top = (w['top'] - pdf_bbox[1]) * zoom_300
                rel_x1 = (w['x1'] - pdf_bbox[0]) * zoom_300
                rel_bottom = (w['bottom'] - pdf_bbox[1]) * zoom_300
                
                json_data["annotations"].append({
                    "text": w['text'],
                    "bbox": [rel_x0, rel_top, rel_x1, rel_bottom]
                })
                
            json_path = os.path.join(self.output_dir, f"{filename_base}.json")
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(json_data, f, indent=2, ensure_ascii=False)
                
            # 清理 plumber 句柄
            self.doc_plumber.close()
            
            self.status_var.set(f"✅ {filename_base} 保存成功！(300 DPI)")
            
            # 视觉反馈：闪烁
            self.canvas.delete(self.rect_id)
            self.rect_start = None

        except Exception as e:
            messagebox.showerror("保存失败", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = CircuitFactoryV3(root)
    root.mainloop()