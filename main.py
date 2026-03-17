import os
import sys
import base64
import json
import requests
import openpyxl
from openpyxl.styles import Alignment
from PIL import Image
import io

# 导入PDF转图片模块
import pdf_to_image

# 配置信息
ARK_API_KEY = "f7aeb2a2-a2cd-493f-b5bf-e2d7d62d75d2"
API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
MODEL_ID = "ep-20250922163156-rm698"

# 图像模型prompt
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
- 不需要提取图中的图标或图片链接，如果遇到，只需要输出一个占位符“图片：不超过15字的简要内容描述”就可以。 
"""

# 目录创建和PDF转图片功能已移动到独立的pdf_to_image.py模块中

def encode_image_to_base64(image_path):
    """
    将图片编码为base64格式
    """
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')



def extract_info_from_image(image_path):
    """
    从图片中提取信息，直接返回API的原始响应内容
    """
    try:
        # 编码图片为base64
        base64_image = encode_image_to_base64(image_path)
        
        # 构建API请求
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {ARK_API_KEY}"
        }
        
        payload = {
            "model": MODEL_ID,
            "messages": [
                {
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        },
                        {
                            "type": "text",
                            "text": IMAGE_MODEL_PROMPT
                        }
                    ],
                    "role": "user"
                }
            ]
        }
        
        # 发送请求
        response = requests.post(API_URL, headers=headers, data=json.dumps(payload))
        response_data = response.json()
        
        # 提取回复内容
        if 'choices' in response_data and len(response_data['choices']) > 0:
            content = response_data['choices'][0]['message']['content']
            
            # 尝试从content中提取纯文本
            if isinstance(content, str):
                return content
            elif isinstance(content, list):
                extracted_text = []
                for item in content:
                    if isinstance(item, dict) and item.get('type') == 'text' and 'text' in item:
                        extracted_text.append(item['text'])
                return "\n".join(extracted_text) if extracted_text else ""
            else:
                print(f"API返回内容格式未知: {type(content)}")
                return str(content) # Fallback
        else:
            print(f"API响应错误: {response_data}")
            return None
    except Exception as e:
        print(f"提取信息时出错: {str(e)}")
        return None

def process_images_and_save_to_excel():
    """
    处理图片并将信息保存到Excel，直接拼接来自同一个PDF文件的不同图片的模型返回内容
    """
    # 创建Excel工作簿
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "产品信息"
    
    # 设置表头
    headers = ["PDF文件", "提取内容"]
    for col, header in enumerate(headers, 1):
        ws.cell(row=1, column=col).value = header
        ws.cell(row=1, column=col).alignment = Alignment(horizontal='center', vertical='center')
    
    row = 2  # 从第二行开始写入数据
    
    # 遍历image目录下的所有PDF目录
    image_dir = 'image'
    for pdf_folder in os.listdir(image_dir):
        pdf_folder_path = os.path.join(image_dir, pdf_folder)
        
        if os.path.isdir(pdf_folder_path):
            print(f"处理目录: {pdf_folder_path}")
            
            # 收集同一PDF文件的所有图片内容
            all_content = []
            
            # 遍历目录中的所有图片，并按页码数字排序
            image_files = []
            for image_file in os.listdir(pdf_folder_path):
                if image_file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    image_files.append(image_file)
            
            # 自然排序，确保 page_1, page_2, ..., page_10 的正确顺序
            image_files.sort(key=lambda x: int(x.split('_')[1].split('.')[0]))

            for image_file in image_files:
                if image_file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    image_path = os.path.join(pdf_folder_path, image_file)
                    
                    # 从文件名中提取页码
                    try:
                        page_num = int(image_file.split('_')[1].split('.')[0])
                    except:
                        page_num = 0
                    
                    print(f"处理图片: {image_path}")
                    
                    # 提取信息
                    response = extract_info_from_image(image_path)
                    
                    if response:
                        # 将页码和内容添加到列表中
                        all_content.append(f"===== 第{page_num}页内容 =====")
                        
                        # 如果是字典，转换为格式化字符串
                        if isinstance(response, dict):
                            content_str = json.dumps(response, ensure_ascii=False, indent=2)
                        else:
                            content_str = str(response)
                            
                        all_content.append(content_str)
                    else:
                        all_content.append(f"===== 第{page_num}页内容 =====")
                        all_content.append("无法从图片中提取信息")
            
            # 将所有内容拼接起来
            combined_content = "\n\n".join(all_content)
            print(combined_content)
            # 保存到TXT文件
            txt_path = os.path.join(image_dir, f'{pdf_folder}.txt')
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(combined_content)
            print(f"内容已保存到TXT文件: {txt_path}")
            
            # 写入Excel
            ws.cell(row=row, column=1).value = pdf_folder  # PDF文件名
            ws.cell(row=row, column=2).value = combined_content  # 拼接的内容
            
            # 设置单元格自动换行
            for col in range(1, 3):
                ws.cell(row=row, column=col).alignment = Alignment(wrap_text=True, vertical='top')
            
            row += 1
    
    # 调整列宽
    ws.column_dimensions[openpyxl.utils.get_column_letter(1)].width = 20
    ws.column_dimensions[openpyxl.utils.get_column_letter(2)].width = 100
    
    # 保存Excel文件
    excel_path = "产品信息汇总.xlsx"
    wb.save(excel_path)
    print(f"信息已保存到Excel文件: {excel_path}")



def main():
    """
    主函数
    """
    # pdf_to_image.create_directories()
    # pdf_to_image.convert_pdf_to_images()
    
    while True:
        print("\n请选择操作:")
        print("1. 提取图片信息并保存到Excel")
        print("0. 退出程序")
        
        choice = input("请输入选项: ")
        
        if choice == "1":
            process_images_and_save_to_excel()
        elif choice == "0":
            print("程序已退出")
            break
        else:
            print("无效选项，请重新输入")

if __name__ == "__main__":
    main()