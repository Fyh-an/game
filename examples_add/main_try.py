import os
import math
import time
import threading as td
import tkinter as tk
from tkinter import filedialog
import pygame
from pygame.locals import *
import live2d.v3 as live2d
import resources
from mediapipe_capture.facial_params import Params
from mediapipe_capture.new_capture_task import capture_task
from live2d.utils import log
from live2d.utils.lipsync import WavHandler

# 根据Live2D版本导入相应参数
if live2d.LIVE2D_VERSION == 3:
    from live2d.v3.params import StandardParams
elif live2d.LIVE2D_VERSION == 2:
    from live2d.v2.params import StandardParams

live2d.setLogEnable(False)

def main():
    pygame.init()
    pygame.mixer.init()
    live2d.init()

    # 窗口设置
    display = (800, 1000)
    pygame.display.set_mode(display, pygame.DOUBLEBUF | pygame.OPENGL)
    pygame.display.set_caption("数字人头部对视与语音口型同步")

    # 初始化Live2D
    if live2d.LIVE2D_VERSION == 3:
        live2d.glewInit()

    # 加载模型
    model = live2d.LAppModel()
    if live2d.LIVE2D_VERSION == 3:
        model.LoadModelJson(os.path.join(
            resources.RESOURCES_DIRECTORY, "v3/Haru/Haru.model3.json"
        ))
    elif live2d.LIVE2D_VERSION == 2:
        model.LoadModelJson(os.path.join(
            resources.RESOURCES_DIRECTORY, "v2/托尔/model0.json"
        ))
    model.Resize(*display)

    # 禁用自动动作，保留自动眨眼
    model.SetAutoBreathEnable(False)
    model.SetAutoBlinkEnable(True)

    # 初始化面部参数
    params = Params()
    params.smooth_factor = 0.6  # 调整平滑因子

    # 启动面部捕捉线程（0表示使用默认摄像头）
    capture_thread = td.Thread(
        target=capture_task,
        args=(params, 0),
        daemon=True
    )
    capture_thread.start()

    # 口型同步相关变量
    wavHandler = WavHandler()
    lipSyncN = 3  # 口型灵敏度系数
    current_audio_path = None
    audio_paused = False
    audio_active = False  # 音频是否正在播放的标志

    # 模型交互变量
    dx: float = 0.0
    dy: float = -4
    scale: float = 5.5
    currentTopClickedPartId = None
    partIds = model.GetPartIds()

    # 打印模型参数信息
    for i in range(model.GetParameterCount()):
        param = model.GetParameter(i)
        log.Debug(
            param.id, param.type, param.value, param.max, param.min, param.default
        )

    # 加载音频文件的函数
    def load_audio_file():
        root = tk.Tk()
        root.withdraw()  # 隐藏主窗口
        file_path = filedialog.askopenfilename(
            title="选择音频文件",
            filetypes=[("音频文件", "*.wav *.mp3 *.ogg"), ("所有文件", "*.*")]
        )
        root.destroy()
        return file_path

    # 点击反馈处理
    def getHitFeedback(x, y):
        t = time.time()
        hitPartIds = model.HitPart(x, y, False)
        print(f"hit part cost: {time.time() - t}s")
        print(f"hit parts: {hitPartIds}")
        if currentTopClickedPartId is not None:
            try:
                pidx = partIds.index(currentTopClickedPartId)
                model.SetPartOpacity(pidx, 1)
                model.SetPartMultiplyColor(pidx, 1.0, 1.0, 1., 1)
            except ValueError:
                pass
        if len(hitPartIds) > 0:
            return hitPartIds[0]
        return None

    running = True
    while running:
        # 事件处理
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            if event.type == pygame.MOUSEBUTTONDOWN:
                x, y = pygame.mouse.get_pos()
                currentTopClickedPartId = getHitFeedback(x, y)
                log.Info(f"Clicked Part: {currentTopClickedPartId}")
                model.SetRandomExpression()
                model.StartRandomMotion(priority=3)
            if event.type == pygame.MOUSEMOTION:
                # 实现拖拽
                model.Drag(*pygame.mouse.get_pos())
                currentTopClickedPartId = getHitFeedback(*pygame.mouse.get_pos())
            if event.type == pygame.KEYDOWN:
                # 模型位置和缩放控制
                if event.key == pygame.K_LEFT:
                    dx -= 0.1
                elif event.key == pygame.K_RIGHT:
                    dx += 0.1
                elif event.key == pygame.K_UP:
                    dy += 0.1
                elif event.key == pygame.K_DOWN:
                    dy -= 0.1
                elif event.key == pygame.K_i:
                    scale += 0.1
                elif event.key == pygame.K_u:
                    scale -= 0.1
                elif event.key == pygame.K_r:
                    model.StopAllMotions()
                    model.ResetPose()
                elif event.key == pygame.K_e:
                    model.ResetExpression()
                # 音频加载和播放控制
                elif event.key == pygame.K_l:
                    audio_path = load_audio_file()
                    if audio_path and os.path.exists(audio_path):
                        current_audio_path = audio_path
                        log.Info(f"已加载音频: {os.path.basename(current_audio_path)}")
                        pygame.mixer.music.stop()
                        audio_active = False
                elif event.key == pygame.K_SPACE:
                    if current_audio_path:
                        if pygame.mixer.music.get_busy():
                            pygame.mixer.music.pause()
                            audio_paused = True
                            audio_active = False
                            log.Info("音频已暂停")
                        else:
                            if audio_paused:
                                pygame.mixer.music.unpause()
                                audio_active = True
                                log.Info("音频已继续")
                            else:
                                pygame.mixer.music.load(current_audio_path)
                                pygame.mixer.music.play()
                                wavHandler.Start(current_audio_path)
                                audio_active = True
                                log.Info(f"开始播放音频: {os.path.basename(current_audio_path)}")
                            audio_paused = False

        if not running:
            break


        if params:
            params.update_params(params)
            
            # 头部姿态映射（核心对视逻辑）
            model.SetParameterValue(
                StandardParams.ParamAngleX, 
                params.AngleX * 1.1,  # 水平旋转增强
                1.0
            )
            model.SetParameterValue(
                StandardParams.ParamAngleY, 
                params.AngleY * 1.1,  # 垂直旋转增强
                1.0
            )
            model.SetParameterValue(
                StandardParams.ParamAngleZ, 
                params.AngleZ * 1.2,  # 倾斜旋转增强
                1.0
            )

            # 眼球追踪映射
            model.SetParameterValue(
                StandardParams.ParamEyeBallX, 
                params.EyeBallX * 1.5,  # 眼球水平移动增强
                1.0
            )

            # 面部表情补充（不包含口部参数，口部由音频单独控制）
            model.SetParameterValue(StandardParams.ParamEyeLOpen, params.EyeLOpen, 1.0)
            model.SetParameterValue(StandardParams.ParamEyeROpen, params.EyeROpen, 1.0)
            model.SetParameterValue(StandardParams.ParamMouthForm, params.MouthForm, 1.0)

        # 处理音频口型同步 - 仅当音频活跃时更新口型，否则口部保持不动
        if audio_active and wavHandler.Update():
            # 仅使用音频控制口型
            model.SetParameterValue(
                StandardParams.ParamMouthOpenY, wavHandler.GetRms() * lipSyncN, 1.0
            )
        elif not audio_active:
            # 无音频输入时，口部保持闭合状态
            model.SetParameterValue(StandardParams.ParamMouthOpenY, 0.0, 1.0)

        # 处理点击部分的视觉反馈
        if currentTopClickedPartId is not None:
            try:
                pidx = partIds.index(currentTopClickedPartId)
                model.SetPartOpacity(pidx, 0.5)
                model.SetPartMultiplyColor(pidx, .0, .0, 1., .9)
            except ValueError:
                pass

        # 设置模型位置和缩放
        model.SetOffset(dx, dy)
        model.SetScale(scale)
        
        # 渲染更新
        live2d.clearBuffer(0.0, 0.0, 0.0, 0.0)  # 黑色背景
        model.Update()
        model.Draw()
        pygame.display.flip()
        pygame.time.wait(int(1000 / 60))  # 60FPS

    # 资源清理
    live2d.dispose()
    pygame.quit()

if __name__ == "__main__":
    main()