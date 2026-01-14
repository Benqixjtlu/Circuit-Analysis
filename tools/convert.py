#将单个 pdfplumber JSON 转换为 Label Studio 格式
import json
import os
import uuid

def convert_single_json(file_path, output_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)

        # 获取图像元数据
        img_width = raw_data.get('width', 0)
        img_height = raw_data.get('height', 0)
        
        image_name = raw_data.get('image', '')

        if img_width == 0 or img_height == 0:
            print(f"[跳过] {os.path.basename(file_path)}: 缺少宽高信息")
            return False

        # 构建 Label Studio 预测结果
        ls_results = []
        for ann in raw_data.get('annotations', []):
            bbox = ann.get('bbox', [])
            text_content = ann.get('text', '')
            
            if len(bbox) != 4:
                continue
                
            x_min, y_min, x_max, y_max = bbox
            
            # 坐标归一化 (0-100%)
            x = (x_min / img_width) * 100
            y = (y_min / img_height) * 100
            w = ((x_max - x_min) / img_width) * 100
            h = ((y_max - y_min) / img_height) * 100
            
            # 创建唯一 ID
            region_id = str(uuid.uuid4())[:8]
            
            result_item = {
                "id": region_id,
                "from_name": "texts",
                "to_name": "image",
                "type": "rectanglelabels",
                "value": {
                    "x": x, "y": y, "width": w, "height": h,
                    "rotation": 0,
                    "rectanglelabels": ["Uncategorized_Text"] #默认标签
                },
                "meta": {
                    "text": text_content
                }
            }
            ls_results.append(result_item)

        # 构建 Label Studio 任务结构
        ls_task = {
            "data": {
                "image": f"/data/local-files/?d=dataset_ls/{image_name}",
                "text": ""
            },
            "predictions": [
                {
                    "model_version": "pdf_extractor_batch_v1",
                    "score": 1.0,
                    "result": ls_results
                }
            ]
        }

        # 保存为新文件（单个任务列表格式）
        output_data = [ls_task]

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
            
        return True

    except Exception as e:
        print(f"[错误] 处理 {os.path.basename(file_path)} 时出错: {e}")
        return False

def batch_process(input_dir, output_dir):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"已创建输出目录: {output_dir}")

    # 获取所有 json 文件
    files = [f for f in os.listdir(input_dir) if f.endswith('.json')]
    total_files = len(files)
    print(f"开始处理，共发现 {total_files} 个 JSON 文件...")

    success_count = 0
    
    for i, filename in enumerate(files):
        input_path = os.path.join(input_dir, filename)
        
        output_path = os.path.join(output_dir, filename)
        
        # 执行转换
        if convert_single_json(input_path, output_path):
            success_count += 1
            print(f"[{i+1}/{total_files}] 转换成功: {filename}")

    print("-" * 30)
    print(f"处理完成！成功: {success_count}，失败: {total_files - success_count}")
    print(f"输出文件位于: {output_dir}/")

# 执行批量处理
if __name__ == "__main__":
    INPUT_FOLDER = 'dataset'       
    OUTPUT_FOLDER = 'dataset_ls2'   
    
    batch_process(INPUT_FOLDER, OUTPUT_FOLDER)