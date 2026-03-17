import os
import fitz  # PyMuPDF
from PIL import Image

def create_directories():
    """
    创建必要的目录
    """
    os.makedirs('image', exist_ok=True)
    os.makedirs('pdf', exist_ok=True)
    
    # 检查PDF目录中的每个PDF文件，并为其创建对应的图片目录
    pdf_dir = 'pdf'
    for pdf_file in os.listdir(pdf_dir):
        if pdf_file.endswith('.pdf'):
            pdf_name = os.path.splitext(pdf_file)[0]
            os.makedirs(os.path.join('image', pdf_name), exist_ok=True)

def convert_pdf_to_images():
    """
    将PDF文件转换为图片，使用PyMuPDF
    """
    pdf_dir = 'pdf'
    
    for pdf_file in os.listdir(pdf_dir):
        if pdf_file.endswith('.pdf'):
            pdf_path = os.path.join(pdf_dir, pdf_file)
            pdf_name = os.path.splitext(pdf_file)[0]
            output_dir = os.path.join('image', pdf_name)
            
            print(f"处理: {pdf_file}")
            
            try:
                # 检查PDF文件是否存在
                if not os.path.exists(pdf_path):
                    print(f"错误: PDF文件 {pdf_path} 不存在")
                    continue
                
                # 使用PyMuPDF打开PDF文件
                pdf_document = fitz.open(pdf_path)
                
                # 检查页数
                if len(pdf_document) == 0:
                    print(f"警告: PDF文件 {pdf_path} 没有页面")
                    continue
                
                print(f"PDF文件 {pdf_path} 共有 {len(pdf_document)} 页")
                
                # 转换每一页为图片
                for page_num, page in enumerate(pdf_document):
                    # 渲染页面为像素图（使用较高的DPI以获得更好的质量）
                    pix = page.get_pixmap(matrix=fitz.Matrix(300/72, 300/72))
                    
                    # 将像素图转换为PIL图像
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    
                    # 保存图像
                    image_path = os.path.join(output_dir, f'page_{page_num+1}.jpg')
                    img.save(image_path, 'JPEG')
                    print(f"  保存页面 {page_num+1}/{len(pdf_document)} 到 {image_path}")
                
                # 关闭PDF文档
                pdf_document.close()
                    
            except Exception as e:
                print(f"转换 {pdf_file} 时出错: {str(e)}")
                import traceback
                print(traceback.format_exc())
    
    print("PDF转图片完成!")

def main():
    """
    独立运行PDF转图片功能的主函数
    """
    print("开始PDF转图片处理...")
    create_directories()
    convert_pdf_to_images()
    print("PDF转图片处理完成!")

if __name__ == "__main__":
    main()