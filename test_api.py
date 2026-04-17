import base64
import os
import sys
from openai import OpenAI

# 配置信息
ARK_API_KEY = "sk-f7485bee592348ce859434005dd6e117"
MODEL_ID = "qwen3.5-flash"

# 初始化 OpenAI 客户端（兼容阿里云百炼）
client = OpenAI(
    api_key=ARK_API_KEY,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

def encode_image_to_base64(image_path):
    """
    将图片编码为base64格式
    """
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def test_api_connection():
    """
    测试API连接是否正常
    """
    try:
        print("正在测试API连接...")
        completion = client.chat.completions.create(
            model=MODEL_ID,
            messages=[
                {"role": "user", "content": "Hello，请用中文回复一句话。"}
            ]
        )
        print("API连接测试成功!")
        print(f"响应内容: {completion.choices[0].message.content}")
        return True
    except Exception as e:
        print(f"API连接测试失败: {str(e)}")
        return False

def test_image_api(image_path):
    """
    测试图像API
    """
    if not os.path.exists(image_path):
        print(f"错误: 图片文件 {image_path} 不存在")
        return
    
    try:
        # 编码图片为base64
        base64_image = encode_image_to_base64(image_path)
        
        print("正在测试图像API...")
        completion = client.chat.completions.create(
            model=MODEL_ID,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        },
                        {
                            "type": "text",
                            "text": "图片主要讲了什么?"
                        }
                    ]
                }
            ]
        )
        print("图像API测试成功!")
        print(f"响应内容: {completion.choices[0].message.content}")
    except Exception as e:
        print(f"图像API测试失败: {str(e)}")

def main():
    print("ARK API 测试工具")
    print("-" * 40)
    
    while True:
        print("\n请选择操作:")
        print("1. 测试API连接")
        print("2. 测试图像API")
        print("0. 退出程序")
        
        choice = input("请输入选项: ")
        
        if choice == "1":
            test_api_connection()
        elif choice == "2":
            image_path = "C:\\Users\\pangyu\\Desktop\\pdf2image_dai\\testimage\\BF200 4G\\page_1.jpg"
            test_image_api(image_path)
        elif choice == "0":
            print("程序已退出")
            break
        else:
            print("无效选项，请重新输入")

if __name__ == "__main__":
    main()