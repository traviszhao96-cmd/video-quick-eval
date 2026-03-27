#!/usr/bin/env python3
"""
将output/summary/level3-高阶目录中的所有summary文件拼接成一个新的文件
"""

import os
import re
import glob

def extract_p_number(filename):
    """从文件名中提取p编号"""
    # 匹配 p28, p29 等模式
    match = re.search(r'p(\d+)', filename)
    if match:
        return int(match.group(1))
    return 0

def merge_level3_advanced_files():
    """合并level3-高阶目录中的所有文件"""
    input_dir = "output/summary/level3-高阶"
    output_file = "output/钦天门紫微斗数高阶课程总结合集.md"
    
    # 获取所有.md文件
    md_files = glob.glob(os.path.join(input_dir, "*.md"))
    
    if not md_files:
        print(f"在目录 {input_dir} 中没有找到.md文件")
        return
    
    print(f"找到 {len(md_files)} 个文件")
    
    # 按p编号排序
    md_files.sort(key=lambda x: extract_p_number(os.path.basename(x)))
    
    # 创建输出目录（如果不存在）
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    total_size = 0
    file_count = 0
    
    with open(output_file, "w", encoding="utf-8") as out_f:
        # 写入文件头
        out_f.write("# 钦天门紫微斗数高阶课程总结合集\n\n")
        out_f.write("本文件包含了钦天门紫微斗数高阶课程的所有视频总结内容。\n\n")
        out_f.write("---\n\n")
        
        # 逐个读取并写入文件
        for i, file_path in enumerate(md_files, 1):
            filename = os.path.basename(file_path)
            p_num = extract_p_number(filename)
            
            try:
                with open(file_path, "r", encoding="utf-8") as in_f:
                    content = in_f.read()
                
                # 写入分隔符和文件信息
                separator = "=" * 80
                out_f.write(f"{separator}\n")
                out_f.write(f"文件 {i}/{len(md_files)}: {filename}\n")
                out_f.write(f"p编号: {p_num:02d}\n")
                out_f.write(f"{separator}\n\n")
                
                # 写入文件内容
                out_f.write(content)
                
                # 如果不是最后一个文件，添加一些间距
                if i < len(md_files):
                    out_f.write("\n\n")
                
                file_size = len(content.encode('utf-8'))
                total_size += file_size
                file_count += 1
                
                print(f"已处理: {filename} (p{p_num:02d}, {file_size}字节)")
                
            except Exception as e:
                print(f"处理文件 {filename} 时出错: {e}")
    
    # 统计信息
    print(f"\n合并完成!")
    print(f"处理文件数: {file_count}/{len(md_files)}")
    print(f"总文件大小: {total_size} 字节 ({total_size/1024:.2f} KB)")
    print(f"输出文件: {output_file}")
    
    # 验证输出文件
    if os.path.exists(output_file):
        output_size = os.path.getsize(output_file)
        print(f"输出文件大小: {output_size} 字节")
        
        # 读取前几行预览
        with open(output_file, "r", encoding="utf-8") as f:
            preview_lines = [next(f) for _ in range(5)]
        print("\n文件前5行预览:")
        for line in preview_lines:
            print(line.rstrip())

if __name__ == "__main__":
    merge_level3_advanced_files()