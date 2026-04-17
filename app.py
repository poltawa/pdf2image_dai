import os
import json
import base64
import openpyxl
from openpyxl.styles import Alignment
from flask import Flask, request, jsonify, render_template, send_file, send_from_directory
from werkzeug.utils import secure_filename
import fitz
from PIL import Image
from openai import OpenAI

app = Flask(__name__)

# ─── 配置 ────────────────────────────────────────────────
ARK_API_KEY = "sk-f7485bee592348ce859434005dd6e117"
MODEL_ID = "qwen3.5-flash"
PDF_DIR = "pdf"
IMAGE_DIR = "image"
EXCEL_PATH = "产品信息汇总.xlsx"

client = OpenAI(
    api_key=ARK_API_KEY,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

IMAGE_MODEL_PROMPT = """
# 角色
你是一个专业的消费电子领域信息提取与整理助手，能精准、完整且合理地提取图中信息（**使用图中原语种输出**），并进行组织编排，以便后续文本模型能够高效阅读和理解这些信息。

## 技能
### 技能 1: 信息提取
1. 当接收到包含图片的任务时，仔细分析图片内容。
2. 运用专业知识和方法，毫无遗漏地提取其中信息。

### 技能 2: 信息整理
1. 将提取到的信息按照逻辑关系进行分类和排序。
2. 以清晰、有条理的方式，适当的格式（比如markdown）呈现整理后的信息，确保利于模型阅读和理解。

## 限制:
- 提取和整理信息时要保证信息的完整性，不能丢失重要内容
- 不需要提取图中的图标或图片链接，如果遇到，只需要输出一个占位符"图片：不超过15字的简要内容描述"就可以。
"""

# ─── 工具函数 ─────────────────────────────────────────────

def safe_pdf_name(filename: str) -> str:
    """清理文件名，保留中文，移除危险字符"""
    filename = os.path.basename(filename)
    for ch in ['/', '\\', '..', '<', '>', ':', '"', '|', '?', '*']:
        filename = filename.replace(ch, '')
    return filename.strip()


def convert_single_pdf(pdf_path: str, pdf_name: str) -> list[str]:
    """将单个 PDF 转换为图片，返回图片路径列表"""
    output_dir = os.path.join(IMAGE_DIR, pdf_name)
    os.makedirs(output_dir, exist_ok=True)

    pdf_document = fitz.open(pdf_path)
    image_paths = []

    for page_num, page in enumerate(pdf_document):
        pix = page.get_pixmap(matrix=fitz.Matrix(300 / 72, 300 / 72))
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        image_path = os.path.join(output_dir, f"page_{page_num + 1}.jpg")
        img.save(image_path, "JPEG")
        image_paths.append(image_path)

    pdf_document.close()
    return image_paths


def extract_info_from_image(image_path: str) -> str:
    """调用 AI 提取单张图片信息"""
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")

    completion = client.chat.completions.create(
        model=MODEL_ID,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                    {"type": "text", "text": IMAGE_MODEL_PROMPT},
                ],
            }
        ],
    )
    content = completion.choices[0].message.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            item["text"] for item in content if isinstance(item, dict) and item.get("type") == "text"
        )
    return str(content)


# ─── 路由 ─────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/images/<path:filename>")
def serve_image(filename):
    """提供图片文件访问"""
    return send_from_directory(IMAGE_DIR, filename)


@app.route("/upload", methods=["POST"])
def upload_pdfs():
    """接收 PDF 文件，保存并转换为图片"""
    files = request.files.getlist("pdfs")
    if not files or not any(f.filename for f in files):
        return jsonify({"error": "没有文件上传"}), 400

    os.makedirs(PDF_DIR, exist_ok=True)
    os.makedirs(IMAGE_DIR, exist_ok=True)

    results = []
    for file in files:
        if not file.filename:
            continue
        filename = safe_pdf_name(file.filename)
        if not filename.lower().endswith(".pdf"):
            continue

        pdf_name = os.path.splitext(filename)[0]
        pdf_path = os.path.join(PDF_DIR, filename)
        file.save(pdf_path)

        try:
            image_paths = convert_single_pdf(pdf_path, pdf_name)
            # 取前 3 张作为预览
            preview_urls = []
            for img_path in image_paths[:3]:
                rel = img_path.replace(IMAGE_DIR + os.sep, "").replace("\\", "/")
                preview_urls.append(f"/images/{rel}")

            results.append(
                {
                    "pdf_name": pdf_name,
                    "folder": f"image/{pdf_name}/",
                    "total_pages": len(image_paths),
                    "preview_urls": preview_urls,
                }
            )
        except Exception as e:
            results.append({"pdf_name": pdf_name, "error": str(e)})

    return jsonify({"results": results})


@app.route("/analyze", methods=["POST"])
def analyze():
    """对 image 目录下的图片调用 AI 解析，生成 Excel"""
    if not os.path.isdir(IMAGE_DIR):
        return jsonify({"error": "image 目录不存在，请先上传 PDF"}), 400

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "产品信息"
    ws.cell(row=1, column=1).value = "PDF文件"
    ws.cell(row=1, column=2).value = "提取内容"
    for col in range(1, 3):
        ws.cell(row=1, column=col).alignment = Alignment(horizontal="center", vertical="center")

    row = 2
    preview_results = []

    for pdf_folder in sorted(os.listdir(IMAGE_DIR)):
        pdf_folder_path = os.path.join(IMAGE_DIR, pdf_folder)
        if not os.path.isdir(pdf_folder_path):
            continue

        image_files = [f for f in os.listdir(pdf_folder_path) if f.lower().endswith((".jpg", ".jpeg", ".png"))]
        try:
            image_files.sort(key=lambda x: int(x.split("_")[1].split(".")[0]))
        except Exception:
            image_files.sort()

        all_content = []
        folder_preview = {"pdf_name": pdf_folder, "pages": []}

        for image_file in image_files:
            image_path = os.path.join(pdf_folder_path, image_file)
            try:
                page_num = int(image_file.split("_")[1].split(".")[0])
            except Exception:
                page_num = 0

            try:
                response = extract_info_from_image(image_path)
            except Exception as e:
                response = f"提取失败: {str(e)}"

            all_content.append(f"===== 第{page_num}页内容 =====")
            all_content.append(response)

            # 只取前 2 页做预览
            if len(folder_preview["pages"]) < 2:
                preview_text = response[:600] + "…" if len(response) > 600 else response
                folder_preview["pages"].append({"page": page_num, "content": preview_text})

        combined_content = "\n\n".join(all_content)

        # 保存 TXT
        txt_path = os.path.join(IMAGE_DIR, f"{pdf_folder}.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(combined_content)

        # 写 Excel
        ws.cell(row=row, column=1).value = pdf_folder
        ws.cell(row=row, column=2).value = combined_content
        for col in range(1, 3):
            ws.cell(row=row, column=col).alignment = Alignment(wrap_text=True, vertical="top")
        row += 1

        preview_results.append(folder_preview)

    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 100
    wb.save(EXCEL_PATH)

    return jsonify({"success": True, "preview": preview_results})


@app.route("/download")
def download_excel():
    """下载 Excel 文件"""
    if not os.path.exists(EXCEL_PATH):
        return jsonify({"error": "Excel 文件不存在，请先执行解析"}), 404
    return send_file(
        os.path.abspath(EXCEL_PATH),
        as_attachment=True,
        download_name="产品信息汇总.xlsx",
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
