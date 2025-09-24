# 参数计算
import numpy as np
from mediapipe_capture.calculation import *
from mediapipe_capture.new_capture_config import *
from mediapipe_capture.math_utils import *

def calculate_eye_openness(points):
    """
    计算眼部开合
    :param points: 所有面部特征点
    :return: 眼部纵横比
    """
    eye_open_ratio = ((euclideanDistance(points[1], points[5]) +
                       euclideanDistance(points[2], points[4])) /
                      2 /
                      euclideanDistance(points[0], points[3]))
    return eye_open_ratio


def calculate_mouth_openness(points):
    """
    计算嘴部开合，同眼睛算法
    """
    return calculate_eye_openness(points)


def calculate_mouth_form(points):
    """
    计算嘴巴纵横比
    :param points: 所有面部特征点
    :return: 嘴巴纵横比
    """
    return euclideanDistance(points[0], points[1])


def calculate_body_angle_x(body_center_x, left_shoulder, right_shoulder):
    perpLeft = abs(left_shoulder.x - body_center_x)
    perpRight = abs(right_shoulder.x - body_center_x)
    return np.degrees(np.arcsin((perpRight - perpLeft) / (perpRight + perpLeft)))


def calculate_eye_ball_x(points):
    # 瞳孔, 左眼角，右眼角
    # 瞳孔 x (-1, 1)
    left_center_x = (points[2][0] + points[1][0]) / 2
    left_eye_ball_x = (points[0][0] - left_center_x) / (points[2][0] - points[1][0]) * 2
    right_center_x = (points[5][0] + points[4][0]) / 2
    right_eye_ball_x = (points[3][0] - right_center_x) / (points[5][0] - points[4][0]) * 2
    return (left_eye_ball_x + right_eye_ball_x) / 2


def calculate_head_position(points, width, height):
    """
    计算头部中心位置（基于关键特征点的平均坐标）
    :param points: 头部关键特征点列表，每个点为(x, y, z)
    :param width: 图像宽度（像素）
    :param height: 图像高度（像素）
    :return: 头部转动角度 (head_turn_x, head_turn_y)
    """
    if not points:
        return (0.0, 0.0)
    
    # 计算所有点的平均坐标作为中心位置
    x_coords = [p[0] for p in points]
    y_coords = [p[1] for p in points]
    z_coords = [p[2] for p in points]  # z坐标反映深度（离摄像头距离）
    
    center_x = sum(x_coords) / len(x_coords)
    center_y = sum(y_coords) / len(y_coords)
    center_z = sum(z_coords) / len(z_coords)
    
    head_pixel_x = int(center_x * width)  # 头部中心的水平像素位置
    head_pixel_y = int(center_y * height)  # 头部中心的垂直像素位置
    
    center_pixel_x = width // 2
    center_pixel_y = height // 2
    
    max_offset_x = width // 4
    max_offset_y = height // 4
    
    offset_x = head_pixel_x - center_pixel_x
    offset_y = center_pixel_y - head_pixel_y 
    
    normalized_x = linearScale_11(offset_x, -max_offset_x, max_offset_x)
    normalized_y = linearScale_11(offset_y, -max_offset_y, max_offset_y)
    
    head_turn_x = clipValue(normalized_x * 30, -30, 30)
    head_turn_y = clipValue(normalized_y * 30, -30, 30)
    
    return (head_turn_x, head_turn_y)