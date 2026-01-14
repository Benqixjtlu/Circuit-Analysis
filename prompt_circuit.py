import os
# 将模型缓存路径改到 D 盘
os.environ["HF_HOME"] = "D:/HG_Models"

import torch
from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
from qwen_vl_utils import process_vision_info
from PIL import Image

# 配置
MODEL_PATH = "Qwen/Qwen2-VL-7B-Instruct"
IMAGE_PATH = "data_labelstudio/Image/test.png" 

print(f"加载模型: {MODEL_PATH} (4-bit mode)...")

# 加载模型 (4-bit 量化)
model = Qwen2VLForConditionalGeneration.from_pretrained(
    MODEL_PATH,
    torch_dtype=torch.float16,
    device_map="auto",
    load_in_4bit=True,   
    trust_remote_code=True
)

# 加载处理器 (图像预处理逻辑)
processor = AutoProcessor.from_pretrained(MODEL_PATH, min_pixels=256*28*28, max_pixels=1280*28*28)

print("模型加载完成，开始测试...")

# 定义测试 Prompt
questions = [
    # 测试 1: 密集区域识别 (OCR + 计数)
    "请仔细看电路图右侧。在二极管 D1 的阴极（右侧）连接了一组并联的电容。请列出这些电容的所有标号（例如 Cout1...）。",
    
    # 测试 2: 空间连接关系 (引脚对应难点)
    "请找到芯片 U1 左侧的 'CS' 引脚。请告诉我，连接在 'CS' 引脚和地（GND）之间的电阻标号是什么？请仔细区分附近的 R_SLP 和 R_CS。",
    
    # 测试 3: 整体功能理解
    "请简要描述这张电路图中，MOSFET M1 是如何被驱动的？它的栅极（Gate）连接到了芯片的哪个引脚？"

    # MOSFET 驱动路径
    "请仔细观察芯片 U1 的 GL 引脚。请描述从 GL 引脚出来的信号连接到了哪个元器件的控制端？中间串联了什么标号的电阻？请给出具体的连线路径。",
    
    # 电流检测回路
    "找到芯片上的 CS 引脚。请问该引脚直接连接的电阻标号是什么？这个电阻的另一端连接到了哪里（是接地还是电源）？",
    
    # 高侧/低侧区分
    "请追踪 SNSP 和 SNSN 这两个引脚。它们分别连接到了电阻 $R_{SNS}$ 的哪两端？请描述它们在电路中的拓扑位置。"

    # 密集区域文本关联测试  目的： 检测模型在元器件密集排列时，能否将文字标签（Label）正确分配给对应的图形符号。
    "请看电路图右侧的二极管 D1 输出端。那里有一排并联的电容。请列出所有这些电容的标号（比如 $C_{OUT1}$ 等）。模型是否能准确区分每一个电容符号对应的具体文本标签？",
    
    # 分压电阻网络
    "请找到连接在 EN 引脚附近的电阻网络。请问 $R_{EN1}$ 和 $R_{EN2}$ 是如何连接的？哪个电阻连接到了 BATT（电池/电源），哪个电阻连接到了地？",
    
    # 功率级环路
    "请描述从输入 BATT 到电感 L1，再到开关管 M1 和二极管 D1 的连接关系。这是一个什么类型的电源拓扑结构？"
]

# 执行推理循环
for i, user_query in enumerate(questions):
    print(f"\n--- 测试 {i+1} ---")
    print(f"问题: {user_query}")

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image", "image": IMAGE_PATH},
                {"type": "text", "text": user_query},
            ],
        }
    ]

    text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    image_inputs, video_inputs = process_vision_info(messages)
    inputs = processor(
        text=[text],
        images=image_inputs,
        videos=video_inputs,
        padding=True,
        return_tensors="pt",
    )
    inputs = inputs.to("cuda")

    # max_new_tokens 控制回答长度
    generated_ids = model.generate(**inputs, max_new_tokens=512)
    
    # 解码输出
    generated_ids_trimmed = [
        out_ids[len(in_ids) :] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
    ]
    output_text = processor.batch_decode(
        generated_ids_trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
    )[0]

    print(f"回答: {output_text}")

print("\n=== 测试结束 ===")