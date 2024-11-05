#
# Copyright (C) 2023, Inria
# GRAPHDECO research group, https://team.inria.fr/graphdeco
# All rights reserved.
#
# This software is free for non-commercial, research and evaluation use
# under the terms of the LICENSE.md file.
#
# For inquiries contact  george.drettakis@inria.fr
#
# python generate_train_data/colmap_convert.py -s train_datasets --no_gpu
import os
import logging
from argparse import ArgumentParser
import shutil

# This Python script is based on the shell converter script provided in the MipNerF 360 repository.
parser = ArgumentParser("Colmap converter")
parser.add_argument("--no_gpu", action='store_true')
parser.add_argument("--skip_matching", action='store_true')
# parser.add_argument("--source_path", "-s", required=True, default='./train_datasets',type=str)
parser.add_argument("--source_path", "-s", default='./train_datasets',type=str)
parser.add_argument("--camera", default="OPENCV", type=str)
parser.add_argument("--colmap_executable", default=r"D:\work_softer\colmap-x64-windows-cuda\bin\colmap.exe", type=str)
parser.add_argument("--resize", action="store_true")
parser.add_argument("--magick_executable", default="", type=str)
args = parser.parse_args()
colmap_command = '"{}"'.format(args.colmap_executable) if len(args.colmap_executable) > 0 else "colmap" # '"D:\\work_softer\\colmap-x64-windows-cuda\\bin\\colmap.exe"'
magick_command = '"{}"'.format(args.magick_executable) if len(args.magick_executable) > 0 else "magick" #  magick
use_gpu = 1 if not args.no_gpu else 0

if not args.skip_matching: # go this way!!!
    os.makedirs(args.source_path + "/distorted/sparse", exist_ok=True)

    # ------------------------------------------------------------------- step1: 特征提取 ----------------------------------------------------------------------------------
    """  
    feature_extractor : 为colmap工具集中的 从图像中提取特征点的命令行工具
    --database_path: 将提取到到特征点信息存放在 该路径下的 *.db文件中
    --image_path images: 这个参数指定了包含输入图像的目录的路径
    --ImageReader.single_camera: 假设所有的图像都来自同一台相机
    --ImageReader.camera_model: 这个参数指定了使用的相机模型为 OPENCV。该模型考虑了相机的畸变，适用于大多数实际情况，尤其是当相机存在一定的畸变时
    --SiftExtraction.use_gpu: 
    
    """
    feat_extracton_cmd = colmap_command + " feature_extractor "\
        "--database_path " + args.source_path + "/distorted/database.db \
        --image_path " + args.source_path + "/input \
        --ImageReader.single_camera 1 \
        --ImageReader.camera_model " + args.camera + " \
        --SiftExtraction.use_gpu " + str(use_gpu)
    exit_code = os.system(feat_extracton_cmd) # train_datasets\distorted\database.db 含有9张图像，数量正常
    if exit_code != 0:
        logging.error(f"Feature extraction failed with code {exit_code}. Exiting.")
        exit(exit_code)

    ## -------------------------------------------------------------------- step2: 特征匹配 -----------------------------------------------------------------------------------
    """
    exhaustive_matcher: 进行特征匹配的方式是将每张图像与其余所有图像进行匹配
    --SiftMatching: 采用sift特征匹配的方式
    """
    feat_matching_cmd = colmap_command + " exhaustive_matcher \
        --database_path " + args.source_path + "/distorted/database.db \
        --SiftMatching.use_gpu " + str(use_gpu)
    exit_code = os.system(feat_matching_cmd)
    if exit_code != 0:
        logging.error(f"Feature matching failed with code {exit_code}. Exiting.")
        exit(exit_code)

    ## --------------------------------------------------------------------- step3: 三维重建 ----------------------------------------------------------------------------------
    ## ------------  通过特征匹配得到的图像对之间的相对位姿信息，结合相机的内参和畸变参数，来构建一个稀疏的三维点云模型 ------------------
    ### Bundle adjustment
    # The default Mapper tolerance is unnecessarily large,
    # decreasing it speeds up bundle adjustment steps.
    """
    --database_path： 里面存储了特征点和匹配信息（step1与step2中获取到的）
    --image_path： 原始图像的位置
    --output_path：重建的稀疏模型（包括三维点云和相机位姿）将被保存在这里。
       --cameras.bin: 包含所有相机的内参和畸变参数。
       --images.bin：包含所有图像的位姿信息。
       --points3D.bin：包含所有三维点的数据。
       
    --Mapper.ba_global_function_tolerance=0.000001: 这是一个高级参数，用于设置全局 bundle adjustment（BA）的函数容忍度
    
    """
    mapper_cmd = (colmap_command + " mapper \
        --database_path " + args.source_path + "/distorted/database.db \
        --image_path "  + args.source_path + "/input \
        --output_path "  + args.source_path + "/distorted/sparse \
        --Mapper.ba_global_function_tolerance=0.000001")
    exit_code = os.system(mapper_cmd)
    if exit_code != 0:
        logging.error(f"Mapper failed with code {exit_code}. Exiting.")
        exit(exit_code)
## --------------------------------------------------------------------- step4: 图像的畸变校正 ----------------------------------------------------------------------------------
### Image undistortion
## We need to undistort our images into ideal pinhole intrinsics. 我们需要将图像还原成理想的针孔特征
img_undist_cmd = (colmap_command + " image_undistorter \
    --image_path " + args.source_path + "/input \
    --input_path " + args.source_path + "/distorted/sparse/0 \
    --output_path " + args.source_path + " \
    --output_type COLMAP")
exit_code = os.system(img_undist_cmd)
if exit_code != 0:
    logging.error(f"Mapper failed with code {exit_code}. Exiting.")
    exit(exit_code)

## ---------------------------------------------------------------------- step5: 文件的简单搬运 ----------------------------------------------------------------------------------
files = os.listdir(args.source_path + "/sparse")
os.makedirs(args.source_path + "/sparse/0", exist_ok=True)
# Copy each file from the source directory to the destination directory 将每个文件从源目录复制到目标目录
for file in files:
    if file == '0':
        continue
    source_file = os.path.join(args.source_path, "sparse", file)
    destination_file = os.path.join(args.source_path, "sparse", "0", file)
    # shutil.move(source_file, destination_file)  # 复制一份保持文件结构不变，同时又符合GS的数据格式
    shutil.copy(source_file, destination_file)

## --------------------------------------------------------------------- step6: 重建模型格式转换-------------------------------------------------------------------------------------------
"""
将重建的模型从二进制格式转换为文本格式或其他支持的格式！====> 方便用户以人类可读的方式查看和编辑 相机参数/相机位姿/三维点云 数据

"""
### Convert .bin to .txt
txt_convert_cmd = colmap_command + " model_converter \
    --input_path " + args.source_path + "/sparse/0 \
    --output_path " + args.source_path + "/sparse/0 \
    --output_type TXT"

exit_code = os.system(txt_convert_cmd)
if exit_code != 0:
    logging.error(f"Convert .bin to .txt failed with code {exit_code}.")
    exit(exit_code)


if(args.resize):  # can't go thsi way！！！
    print("Copying and resizing...")

    # Resize images.
    os.makedirs(args.source_path + "/images_2", exist_ok=True)
    os.makedirs(args.source_path + "/images_4", exist_ok=True)
    os.makedirs(args.source_path + "/images_8", exist_ok=True)
    # Get the list of files in the source directory 获取源目录中的文件列表
    files = os.listdir(args.source_path + "/images")
    # Copy each file from the source directory to the destination directory 将每个文件从源目录复制到目标目录
    for file in files:
        source_file = os.path.join(args.source_path, "images", file)

        destination_file = os.path.join(args.source_path, "images_2", file)
        shutil.copy2(source_file, destination_file)
        exit_code = os.system(magick_command + " mogrify -resize 50% " + destination_file)
        if exit_code != 0:
            logging.error(f"50% resize failed with code {exit_code}. Exiting.")
            exit(exit_code)

        destination_file = os.path.join(args.source_path, "images_4", file)
        shutil.copy2(source_file, destination_file)
        exit_code = os.system(magick_command + " mogrify -resize 25% " + destination_file)
        if exit_code != 0:
            logging.error(f"25% resize failed with code {exit_code}. Exiting.")
            exit(exit_code)

        destination_file = os.path.join(args.source_path, "images_8", file)
        shutil.copy2(source_file, destination_file)
        exit_code = os.system(magick_command + " mogrify -resize 12.5% " + destination_file)
        if exit_code != 0:
            logging.error(f"12.5% resize failed with code {exit_code}. Exiting.")
            exit(exit_code)

print("Sparse Reconstruction Done.")


### Dense Reconstruction and Depth Map Generation
## We will use the patch match stereo algorithm for dense reconstruction.
## --------------------------------------------------------------------- step7: -------------------------------------------------------------------------------------------
"""


"""
dense_recon_cmd = colmap_command + " patch_match_stereo \
    --workspace_path " + args.source_path + " \
    --workspace_format COLMAP" + " \
    --PatchMatchStereo.geom_consistency true"

exit_code = os.system(dense_recon_cmd)
if exit_code != 0:
    logging.error(f"Dense reconstruction failed with code {exit_code}. ")
    exit(exit_code)

print("Depth map generation have been completed successfully.")


