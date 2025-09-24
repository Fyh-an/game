# 修改摄像头初始化部分（原代码中启动面部捕捉线程处）
# 原代码：
# capture_thread = td.Thread(
#     target=capture_task,
#     args=(params, 0),  # 0是本地摄像头索引
#     daemon=True
# )

# 新代码：支持外部摄像头URL
def main():
    # ... 其他初始化代码 ...

    # 外部摄像头URL（例如RTSP流）
    external_cam_url = "rtsp://username:password@external-camera-ip:port/stream"  # 替换为实际URL
    
    # 启动面部捕捉线程（传入URL而非设备索引）
    capture_thread = td.Thread(
        target=capture_task,
        args=(params, external_cam_url),  # 传入外部摄像头URL
        daemon=True
    )
    capture_thread.start()



# mediapipe_capture/new_capture_task.py 中修改capture_task函数
import cv2

def capture_task(params, source):
    # 原逻辑：使用cv2.VideoCapture(source)，source为设备索引
    # 扩展支持URL：
    cap = cv2.VideoCapture(source)  # OpenCV支持直接通过URL打开网络流
    if not cap.isOpened():
        raise ValueError(f"无法打开视频源: {source}")
    
    # ... 后续处理逻辑不变 ...
##################################################################################################################
import requests
from io import BytesIO
import pyaudio  # 用于实时播放音频流

def main():
    # ... 其他初始化代码 ...

    # 外部音频API配置
    external_audio_api = "https://api.example.com/realtime-audio"  # 替换为实际API地址
    audio_format = pyaudio.paInt16
    channels = 1
    rate = 44100
    chunk = 1024

    # 初始化音频播放器
    p = pyaudio.PyAudio()
    stream = p.open(format=audio_format,
                    channels=channels,
                    rate=rate,
                    output=True,
                    frames_per_buffer=chunk)

    # 替换原音频播放逻辑（空格键控制部分）
    # 原代码中elif event.key == pygame.K_SPACE: 部分改为：
    elif event.key == pygame.K_SPACE:
        if audio_active:
            # 停止播放
            stream.stop_stream()
            audio_active = False
            log.Info("外部音频已停止")
        else:
            # 启动外部音频流
            audio_active = True
            log.Info("开始播放外部音频流")
            
            # 启动音频接收线程
            def audio_receive_task():
                while audio_active:
                    try:
                        # 从API获取实时音频数据
                        response = requests.get(external_audio_api, stream=True)
                        for block in response.iter_content(chunk_size=chunk):
                            if not audio_active:
                                break
                            stream.write(block)  # 播放音频
                            # 计算音频能量用于口型同步
                            wavHandler.UpdateFromStream(block)  # 需要扩展WavHandler支持流输入
                    except Exception as e:
                        log.Error(f"音频流错误: {e}")
                        audio_active = False

            td.Thread(target=audio_receive_task, daemon=True).start()




import numpy as np

class WavHandler:
    # ... 原有代码 ...

    def UpdateFromStream(self, audio_block):
        # 将音频块转换为numpy数组计算RMS
        audio_data = np.frombuffer(audio_block, dtype=np.int16)
        rms = np.sqrt(np.mean(np.square(audio_data)))
        self.current_rms = rms / 32768.0  # 归一化到0-1范围
        return True

    def GetRms(self):
        return self.current_rms