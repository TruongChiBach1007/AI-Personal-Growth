% =========================================================================
% BÀI TẬP MATLAB (1) - XỬ LÝ TÍN HIỆU ĐIỆN TIM (ECG)
% Họ và tên: Mai Văn Đồng
% MSSV: 25023464
% =========================================================================

clear; clc; close all;

%% 1. Đọc dữ liệu từ file ecg.txt
% File gồm 2 cột: cột 1 là thời gian (giây), cột 2 là biên độ (Volt)
data = load('ecg.txt'); 
t = data(:, 1);      % Cột thời gian (s)
ecg = data(:, 2);    % Cột giá trị tín hiệu ECG (V)

Fs = 250;            % Tốc độ lấy mẫu 250 Hz

%% 2. Lấy 2 đoạn tín hiệu (mỗi đoạn dài 10s)
% Đoạn 1: từ giây thứ 50 đến 60 (tín hiệu bình thường)
idx1 = (t >= 50) & (t <= 60);
t1 = t(idx1);
ecg1 = ecg(idx1);

% Đoạn 2: từ giây thứ 250 đến 260 (tín hiệu nhiễu do cử động cơ ngực)
idx2 = (t >= 250) & (t <= 260);
t2 = t(idx2);
ecg2 = ecg(idx2);

% Vẽ đồ thị hiển thị 2 đoạn tín hiệu gốc
figure('Name', 'Tin hieu ECG goc - Mai Van Dong (25023464)', 'NumberTitle', 'off');

subplot(2, 1, 1);
plot(t1, ecg1, 'b', 'LineWidth', 1);
title('Đoạn tín hiệu 1 gốc (50s - 60s): Tín hiệu bình thường');
xlabel('Thời gian (s)');
ylabel('Điện áp (V)');
xlim([50 60]);
grid on;

subplot(2, 1, 2);
plot(t2, ecg2, 'r', 'LineWidth', 1);
title('Đoạn tín hiệu 2 gốc (250s - 260s): Tín hiệu nhiễu do cử động cơ ngực');
xlabel('Thời gian (s)');
ylabel('Điện áp (V)');
xlim([250 260]);
grid on;

%% 3. Thiết kế bộ lọc thông dải (Band-pass filter) 5Hz - 30Hz
% Sử dụng bộ lọc Butterworth bậc 4 để loại bỏ tần số < 5Hz và > 30Hz
f_low = 5;           % Tần số cắt dưới (Hz) - loại bỏ trôi đường nền
f_high = 30;         % Tần số cắt trên (Hz) - loại bỏ nhiễu tần số cao
order = 4;           % Bậc của bộ lọc

% Chuẩn hóa tần số cắt theo tần số Nyquist (Fs/2)
Wn = [f_low, f_high] / (Fs / 2);
[b, a] = butter(order, Wn, 'bandpass');

% Lọc toàn bộ tín hiệu (dùng filtfilt để tránh lệch pha tín hiệu ECG)
ecg_filtered = filtfilt(b, a, ecg);

% Tách lại 2 đoạn tín hiệu tương ứng sau khi lọc
ecg1_filtered = ecg_filtered(idx1);
ecg2_filtered = ecg_filtered(idx2);

%% 4. Hiển thị 2 đoạn tín hiệu sau khi đã được lọc nhiễu
figure('Name', 'Tin hieu ECG sau khi loc - Mai Van Dong (25023464)', 'NumberTitle', 'off');

subplot(2, 1, 1);
plot(t1, ecg1_filtered, 'b', 'LineWidth', 1);
title('Đoạn tín hiệu 1 sau lọc thông dải 5Hz - 30Hz (50s - 60s)');
xlabel('Thời gian (s)');
ylabel('Điện áp (V)');
xlim([50 60]);
grid on;

subplot(2, 1, 2);
plot(t2, ecg2_filtered, 'r', 'LineWidth', 1);
title('Đoạn tín hiệu 2 sau lọc thông dải 5Hz - 30Hz (250s - 260s)');
xlabel('Thời gian (s)');
ylabel('Điện áp (V)');
xlim([250 260]);
grid on;