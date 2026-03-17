# PDF转图片并提取信息工具

这个Python项目可以将PDF文件转换为图片，并使用图像模型API提取图片中的信息，最后将提取的信息整合到Excel文件中。

## 功能特点

1. 将PDF文件的每一页转换为图片
2. 调用图像模型API提取图片中的信息
3. 将提取的信息整合到Excel文件中
4. 支持批量处理多个PDF文件

## 目录结构

```
├── pdf/                # 存放PDF文件的目录
├── image/              # 存放转换后图片的目录
├── main.py             # 主程序
├── requirements.txt    # 项目依赖
└── README.md           # 项目说明
```

## 安装依赖

```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 使用方法

1. 将需要处理的PDF文件放入`pdf`目录中
2. 运行主程序

```bash
python main.py
```

3. 程序会自动将PDF转换为图片并保存到`image`目录中
4. 当提示输入选项时，输入`1`开始提取图片信息并保存到Excel
5. 处理完成后，结果将保存在`extraction_results.xlsx`文件中

## 注意事项

- 需要安装poppler-utils才能使用pdf2image库
  - Windows: 下载[poppler for Windows](https://github.com/oschwartz10612/poppler-windows/releases/)并添加到环境变量
  - Linux: `sudo apt-get install poppler-utils`
  - macOS: `brew install poppler`
- API密钥已在代码中配置，无需额外设置