#环境测试代码
#如果没有报错，GPU 显示正常，就可以进行测试了
import torch
import transformers
import bitsandbytes

print(f"Python Environment Check:")
print(f"-------------------------")
print(f"PyTorch Version: {torch.__version__}")
print(f"CUDA Available:  {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"GPU Name:        {torch.cuda.get_device_name(0)}")
    print(f"CUDA Version:    {torch.version.cuda}")

print(f"Transformers:    {transformers.__version__}")
print(f"BitsAndBytes:    {bitsandbytes.__version__}")

try:
    from qwen_vl_utils import process_vision_info
    print("Qwen-VL-Utils:   Loaded Successfully")
except ImportError:
    print("Qwen-VL-Utils:   FAILED to load")
