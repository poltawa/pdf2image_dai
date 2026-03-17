import requests
import json
import base64
import os
import sys

# 配置信息
ARK_API_KEY = "f7aeb2a2-a2cd-493f-b5bf-e2d7d62d75d2"
API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
MODEL_ID = "ep-20250922163156-rm698"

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
        # 构建一个简单的API请求来测试连接
        payload = {
            "model": MODEL_ID,
            "messages": [
                {
                    "content": "Hello",
                    "role": "user"
                }
            ]
        }
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {ARK_API_KEY}"
        }
        
        # 发送请求
        print("正在测试API连接...")
        response = requests.post(API_URL, headers=headers, json=payload)
        response_data = response.json()
        
        # 检查响应是否包含错误
        if 'error' in response_data:
            print(f"API连接测试失败: {response_data['error']['message']}")
            return False
        else:
            print("API连接测试成功!")
            print(f"响应内容: {response_data['choices'][0]['message']['content']}")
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
                            "text": "图片主要讲了什么?"
                        }
                    ],
                    "role": "user"
                }
            ]
        }
        
        # 发送请求
        print("正在测试图像API...")
        response = requests.post(API_URL, headers=headers, json=payload)
        response_data = response.json()
        
        # 检查响应
        if 'error' in response_data:
            print(f"图像API测试失败: {response_data['error']['message']}")
        else:
            print("图像API测试成功!")
            print(f"响应内容: {response_data['choices'][0]['message']['content']}")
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
            image_path = "C:\\Users\\pangyu\\Desktop\\pdf2image\\testimage\\BF200 4G\\page_1.jpg"
            test_image_api(image_path)
        elif choice == "0":
            print("程序已退出")
            break
        else:
            print("无效选项，请重新输入")

if __name__ == "__main__":
    main()