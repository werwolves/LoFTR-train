from tqdm import tqdm
import os
def get_undeal_dir(root_dir):
    # step0: 跳过已经处理好的数据
    undeal_dirs_list = []
    for data in os.listdir(root_dir):
        is_need = os.path.join(root_dir, data, 'scene_hou')
        if os.path.exists(is_need):
            continue
        undeal_dirs_list.append(os.path.join(root_dir, data))
    return undeal_dirs_list

def sig_process_deal(ful_file_path):
    # print(f'ful_file_path:{ful_file_path},hhhhh')
    for file_path in tqdm(ful_file_path):
            need_op_dir = file_path 
            os.system(f"python generate_train_data/colmap_convert.py -s {need_op_dir}")
            # step2
            depth_map_dir = os.path.join(need_op_dir, "stereo", "depth_maps")
            normal_map_dir = os.path.join(need_op_dir, "stereo", "normal_maps")
            output_dir= os.path.join(need_op_dir, "h5")
            os.system(f"python generate_train_data/read_depth.py --depth_map_dir={depth_map_dir} --normal_map_dir={normal_map_dir} --output_dir={output_dir}")
            # step3
            os.system(f"python generate_train_data/preprocess_scene.py --base_path {need_op_dir} --scene_name scene_hou")
import multiprocessing
def mul_process(root_dir, num_processes):
    files = get_undeal_dir(root_dir)
    # print(f'files:{len(files)}')
    # 计算每个进程应该处理的文件数量
    files_per_process = len(files) // num_processes
    
    # 创建进程列表
    processes = []
    for i in range(num_processes):
        # 计算每一个进程的文件范围
        start = i * files_per_process
        end = None if i == num_processes -1 else (i+1) * files_per_process
        process_files_list = files[start:end]
        
        # 创建并启动进程
        p = multiprocessing.Process(target=sig_process_deal, args=(process_files_list,))
        processes.append(p)
        p.start()
    # 等待所有进程结束
    for p in processes:
        p.join()
if __name__ == "__main__":
    mul_process("datasets",9) 
