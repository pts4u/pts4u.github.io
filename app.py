from flask import Flask, request, redirect, url_for, send_from_directory
from flask import render_template_string, jsonify
from PIL import Image, ImageFilter
import os
import uuid
import numpy as np
from collections import Counter
import math
import json

app = Flask(__name__)

# Thư mục lưu ảnh
UPLOAD_FOLDER = "img_input"
OUTPUT_FOLDER = "img_output"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Lưu ma trận hiện tại
current_matrix = None


# Route trả về file CSS và JavaScript
@app.route("/style.css")
def serve_css():
    try:
        return send_from_directory(".", "style.css")
    except FileNotFoundError:
        return "CSS file not found", 404


@app.route("/script.js")
def serve_js():
    try:
        return send_from_directory(".", "script.js")
    except FileNotFoundError:
        return "JavaScript file not found", 404


def load_html():
    try:
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "<html><body><h1>Error: index.html not found</h1></body></html>"


@app.route("/")
def index():
    html = load_html()
    original = request.args.get("orig")
    gray = request.args.get("gray")
    binary = request.args.get("binary")
    red_channel = request.args.get("red")
    green_channel = request.args.get("green")
    blue_channel = request.args.get("blue")
    alpha_channel = request.args.get("alpha")

    return render_template_string(
        html,
        original=original,
        gray=gray,
        binary=binary,
        red_channel=red_channel,
        green_channel=green_channel,
        blue_channel=blue_channel,
        alpha_channel=alpha_channel,
    )


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("image")
    if not file or file.filename == "":
        return redirect(url_for("index"))

    ext = os.path.splitext(file.filename)[1].lower()
    filename = f"{uuid.uuid4().hex}{ext}"

    file.save(os.path.join(UPLOAD_FOLDER, filename))
    return redirect(url_for("index", orig=filename))


@app.route("/check_alpha", methods=["POST"])
def check_alpha():
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        image = Image.open(orig_path)
        mode = image.mode
        has_alpha = mode in ("RGBA", "LA", "PA")

        if mode == "RGBA":
            channels = 4
        elif mode == "RGB":
            channels = 3
        elif mode in ("LA", "PA"):
            channels = 2
        elif mode == "L":
            channels = 1
        else:
            channels = len(image.getbands())

        return jsonify(
            {
                "success": True,
                "has_alpha": has_alpha,
                "mode": mode,
                "channels": channels,
            }
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/extract_alpha", methods=["POST"])
def extract_alpha():
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        image = Image.open(orig_path)

        if image.mode not in ("RGBA", "LA", "PA"):
            return (
                jsonify(
                    {
                        "success": False,
                        "error": f"Ảnh không có kênh Alpha (mode: {image.mode})",
                    }
                ),
                400,
            )

        if image.mode != "RGBA":
            image = image.convert("RGBA")

        channels = image.split()
        alpha_channel = channels[3]

        alpha_filename = f"alpha_{orig_filename}"
        base_name = os.path.splitext(alpha_filename)[0]
        alpha_filename = f"{base_name}.png"
        alpha_path = os.path.join(OUTPUT_FOLDER, alpha_filename)

        alpha_channel.save(alpha_path)

        return jsonify({"success": True, "alpha_filename": alpha_filename})

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/convert", methods=["POST"])
def convert():
    orig_filename = request.form.get("orig_filename")
    if not orig_filename:
        return redirect(url_for("index"))

    orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
    if not os.path.exists(orig_path):
        return redirect(url_for("index"))

    try:
        image = Image.open(orig_path).convert("L")
        gray_filename = f"gray_{orig_filename}"
        gray_path = os.path.join(OUTPUT_FOLDER, gray_filename)
        image.save(gray_path)
        return redirect(url_for("index", orig=orig_filename, gray=gray_filename))

    except Exception as e:
        return redirect(url_for("index", orig=orig_filename))


@app.route("/convert_binary", methods=["POST"])
def convert_binary():
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")
        threshold = data.get("threshold", 127)

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        image = Image.open(orig_path)

        if image.mode != "L":
            image = image.convert("L")

        img_array = np.array(image)
        binary_array = (img_array > threshold).astype(np.uint8) * 255

        binary_image = Image.fromarray(binary_array, mode="L")

        binary_filename = f"binary_{threshold}_{orig_filename}"
        binary_path = os.path.join(OUTPUT_FOLDER, binary_filename)

        binary_image.save(binary_path)

        return jsonify(
            {
                "success": True,
                "binary_filename": binary_filename,
                "threshold": threshold,
            }
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/extract_channel", methods=["POST"])
def extract_channel():
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")
        channel = data.get("channel", "red").lower()

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        if channel not in ["red", "green", "blue"]:
            return jsonify({"success": False, "error": "Kênh màu không hợp lệ"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        image = Image.open(orig_path)

        if image.mode != "RGB":
            image = image.convert("RGB")

        img_array = np.array(image)

        channel_array = np.zeros_like(img_array)

        channel_index = {"red": 0, "green": 1, "blue": 2}[channel]

        channel_array[:, :, channel_index] = img_array[:, :, channel_index]

        channel_image = Image.fromarray(channel_array.astype(np.uint8), mode="RGB")

        channel_filename = f"{channel}_{orig_filename}"
        channel_path = os.path.join(OUTPUT_FOLDER, channel_filename)

        channel_image.save(channel_path)

        return jsonify(
            {"success": True, "channel_filename": channel_filename, "channel": channel}
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/calculate_stats", methods=["POST"])
def calculate_stats():
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        image = Image.open(orig_path)
        if image.mode != "L":
            image = image.convert("L")

        img_array = np.array(image, dtype=np.float32)

        # Độ sáng
        brightness = float(np.mean(img_array))

        # Độ tương phản
        contrast = float(np.std(img_array))

        # Entropy
        hist, _ = np.histogram(img_array, bins=256, range=(0, 256))
        hist = hist[hist > 0]
        hist_normalized = hist / hist.sum()
        entropy = float(-np.sum(hist_normalized * np.log2(hist_normalized)))

        # Độ sắc nét
        laplacian = np.array([[0, -1, 0], [-1, 4, -1], [0, -1, 0]], dtype=np.float32)
        sharpness_map = np.abs(
            np.convolve(img_array.flatten(), laplacian.flatten(), mode="same")
        )
        sharpness = float(np.mean(sharpness_map))

        return jsonify(
            {
                "success": True,
                "brightness": round(brightness, 2),
                "contrast": round(contrast, 2),
                "entropy": round(entropy, 4),
                "sharpness": round(sharpness, 2),
            }
        )

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


# Thêm route này vào app.py, sau route /calculate_stats


@app.route("/extract_matrix_from_image", methods=["POST"])
def extract_matrix_from_image():
    """Trích xuất ma trận từ ảnh đã tải lên"""
    global current_matrix

    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")
        max_size = data.get("max_size", 50)  # Giới hạn kích thước ma trận

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        # Mở ảnh và chuyển sang xám
        image = Image.open(orig_path)
        if image.mode != "L":
            image = image.convert("L")

        # Lấy kích thước ảnh
        width, height = image.size

        # Nếu ảnh quá lớn, resize về kích thước phù hợp
        if width > max_size or height > max_size:
            # Tính tỷ lệ để giữ tỷ lệ khung hình
            ratio = min(max_size / width, max_size / height)
            new_width = int(width * ratio)
            new_height = int(height * ratio)
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            width, height = new_width, new_height

        # Chuyển ảnh thành numpy array (ma trận)
        img_array = np.array(image, dtype=np.float32)

        # Lưu vào biến global
        current_matrix = img_array

        # Tính thống kê
        stats = calculate_matrix_stats(current_matrix)

        return jsonify(
            {
                "success": True,
                "rows": height,
                "cols": width,
                "matrix": current_matrix.tolist(),
                "stats": stats,
                "message": f"Đã trích xuất ma trận {height}x{width} từ ảnh",
            }
        )

    except Exception as e:
        print(f"Error in extract_matrix_from_image: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


# ===== CHỨC NĂNG MA TRẬN =====


def parse_matrix_input(matrix_str):
    """Parse ma trận từ chuỗi nhập vào"""
    try:
        lines = matrix_str.strip().split("\n")
        matrix = []

        for line in lines:
            # Xóa các ký tự [ ] và tách số
            line = line.replace("[", "").replace("]", "").strip()
            if line:
                row = [int(x) for x in line.split()]
                matrix.append(row)

        return np.array(matrix, dtype=np.float32)
    except:
        return None


def calculate_matrix_stats(matrix):
    """Tính 4 chỉ số cho ma trận"""
    if matrix is None or matrix.size == 0:
        return None

    flat = matrix.flatten()

    # Độ sáng
    brightness = float(np.mean(flat))

    # Độ tương phản
    contrast = float(np.std(flat))

    # Entropy
    hist, _ = np.histogram(flat, bins=256, range=(0, 256))
    hist = hist[hist > 0]
    if len(hist) == 0:
        entropy = 0.0
    else:
        hist_normalized = hist / hist.sum()
        entropy = float(-np.sum(hist_normalized * np.log2(hist_normalized)))

    # Độ sắc nét (sử dụng Laplacian)
    if matrix.shape[0] >= 3 and matrix.shape[1] >= 3:
        laplacian = np.array([[0, -1, 0], [-1, 4, -1], [0, -1, 0]], dtype=np.float32)
        sharpness_map = np.abs(np.convolve(flat, laplacian.flatten(), mode="same"))
        sharpness = float(np.mean(sharpness_map))
    else:
        sharpness = 0.0

    return {
        "brightness": round(brightness, 2),
        "contrast": round(contrast, 2),
        "entropy": round(entropy, 4),
        "sharpness": round(sharpness, 2),
    }


@app.route("/load_matrix", methods=["POST"])
def load_matrix():
    """Tải ma trận từ input"""
    global current_matrix
    try:
        data = request.get_json()
        matrix_str = data.get("matrix_input", "")

        matrix = parse_matrix_input(matrix_str)

        if matrix is None:
            return (
                jsonify({"success": False, "error": "Định dạng ma trận không hợp lệ"}),
                400,
            )

        current_matrix = matrix

        return jsonify(
            {
                "success": True,
                "rows": matrix.shape[0],
                "cols": matrix.shape[1],
                "matrix": matrix.tolist(),
            }
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/load_default_matrix", methods=["POST"])
def load_default_matrix():
    """Tải ma trận ví dụ mặc định"""
    global current_matrix
    try:
        # Ma trận ví dụ từ bài tập
        default_m = [
            [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
            [1, 2, 2, 3, 1, 1, 1, 7, 2, 1],
            [1, 2, 3, 2, 1, 1, 5, 3, 6, 1],
            [1, 3, 2, 2, 1, 1, 0, 4, 1, 1],
            [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
            [1, 0, 0, 0, 1, 1, 1, 1, 1, 1],
            [1, 0, 7, 7, 1, 1, 1, 1, 1, 1],
            [1, 0, 7, 7, 1, 1, 1, 1, 1, 1],
            [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
            [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
        ]

        current_matrix = np.array(default_m, dtype=np.float32)

        return jsonify(
            {
                "success": True,
                "rows": 10,
                "cols": 10,
                "matrix": current_matrix.tolist(),
            }
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/calculate_matrix_stats", methods=["POST"])
def calculate_matrix_stats_route():
    """Tính 4 chỉ số cho ma trận hiện tại"""
    global current_matrix

    try:
        if current_matrix is None:
            return jsonify({"success": False, "error": "Chưa có ma trận được tải"}), 400

        stats = calculate_matrix_stats(current_matrix)

        return jsonify(
            {
                "success": True,
                "stats": stats,
                "matrix_shape": list(current_matrix.shape),
            }
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/calculate_submatrix", methods=["POST"])
def calculate_submatrix():
    """Tính 4 chỉ số cho ma trận con"""
    global current_matrix

    try:
        if current_matrix is None:
            return jsonify({"success": False, "error": "Chưa có ma trận được tải"}), 400

        data = request.get_json()
        submatrix_type = data.get("type", "A")  # A, B, hoặc C

        # Định nghĩa ma trận con (1-indexed → 0-indexed)
        if submatrix_type == "A":
            # A = M(2:4, 2:4) → rows 1:4, cols 1:4
            submatrix = current_matrix[1:4, 1:4]
            name = "A (rows 2:4, cols 2:4)"
        elif submatrix_type == "B":
            # B = M(7:9, 2:4) → rows 6:9, cols 1:4
            submatrix = current_matrix[6:9, 1:4]
            name = "B (rows 7:9, cols 2:4)"
        elif submatrix_type == "C":
            # C = M(2:4, 6:8) → rows 1:4, cols 5:8
            submatrix = current_matrix[1:4, 5:8]
            name = "C (rows 2:4, cols 6:8)"
        else:
            return (
                jsonify({"success": False, "error": "Loại ma trận con không hợp lệ"}),
                400,
            )

        stats = calculate_matrix_stats(submatrix)

        return jsonify(
            {
                "success": True,
                "submatrix_name": name,
                "submatrix": submatrix.tolist(),
                "stats": stats,
            }
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/img_input/<path:filename>")
def serve_input(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route("/img_output/<path:filename>")
def serve_output(filename):
    return send_from_directory(OUTPUT_FOLDER, filename)


# Thêm vào file app.py, sau các route hiện có

# ===== CHỨC NĂNG 1: ẢNH ÂM BẢN =====


@app.route("/convert_negative", methods=["POST"])
def convert_negative():
    """Chuyển ảnh xám thành ảnh âm bản theo công thức s = 255 - r"""
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        # Mở ảnh và chuyển sang xám
        image = Image.open(orig_path)
        if image.mode != "L":
            image = image.convert("L")

        # Chuyển thành numpy array
        img_array = np.array(image, dtype=np.float32)

        # Áp dụng công thức âm bản: s = 255 - r
        negative_array = 255 - img_array

        # Chuyển về uint8
        negative_array = np.clip(negative_array, 0, 255).astype(np.uint8)

        # Tạo ảnh từ array
        negative_image = Image.fromarray(negative_array, mode="L")

        # Lưu ảnh
        negative_filename = f"negative_{orig_filename}"
        base_name = os.path.splitext(negative_filename)[0]
        negative_filename = f"{base_name}.png"
        negative_path = os.path.join(OUTPUT_FOLDER, negative_filename)

        negative_image.save(negative_path)

        return jsonify({"success": True, "negative_filename": negative_filename})

    except Exception as e:
        print(f"Error in convert_negative: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


# ===== CHỨC NĂNG 2: BIẾN ĐỔI LOGARIT =====


@app.route("/apply_log_transform", methods=["POST"])
def apply_log_transform():
    """Nâng cao chất lượng ảnh bằng hàm logarit: s = c * log(1 + r)"""
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")
        log_constant = data.get("log_constant", 1.0)
        log_base = data.get("log_base", 10)

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        # Mở ảnh và chuyển sang xám
        image = Image.open(orig_path)
        if image.mode != "L":
            image = image.convert("L")

        # Chuyển thành numpy array và chuẩn hóa về [0, 1]
        img_array = np.array(image, dtype=np.float32)
        img_normalized = img_array / 255.0

        # Áp dụng công thức logarit: s = c * log_base(1 + r)
        # Chuyển đổi công thức: log_b(x) = ln(x) / ln(b)
        log_array = log_constant * np.log(1 + img_normalized) / np.log(log_base)

        # Chuẩn hóa về [0, 255]
        log_array_normalized = (log_array - log_array.min()) / (
            log_array.max() - log_array.min() + 1e-8
        )
        log_array_scaled = (log_array_normalized * 255).astype(np.uint8)

        # Tạo ảnh từ array
        log_image = Image.fromarray(log_array_scaled, mode="L")

        # Lưu ảnh
        log_filename = f"log_c{log_constant}_b{log_base}_{orig_filename}"
        base_name = os.path.splitext(log_filename)[0]
        log_filename = f"{base_name}.png"
        log_path = os.path.join(OUTPUT_FOLDER, log_filename)

        log_image.save(log_path)

        return jsonify(
            {
                "success": True,
                "log_filename": log_filename,
                "constant": log_constant,
                "base": log_base,
            }
        )

    except Exception as e:
        print(f"Error in apply_log_transform: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


# ===== CHỨC NĂNG 3: BIẾN ĐỔI LOGARIT NGƯỢC =====


@app.route("/apply_inverse_log_transform", methods=["POST"])
def apply_inverse_log_transform():
    """Biến đổi logarit ngược: r = e^(s/c) - 1"""
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")
        log_constant = data.get("log_constant", 1.0)
        log_base = data.get("log_base", 10)

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        # Mở ảnh và chuyển sang xám
        image = Image.open(orig_path)
        if image.mode != "L":
            image = image.convert("L")

        # Chuyển thành numpy array và chuẩn hóa về [0, 1]
        img_array = np.array(image, dtype=np.float32)
        img_normalized = img_array / 255.0

        # Áp dụng công thức logarit ngược: r = base^(s/c) - 1
        inverse_log_array = np.power(log_base, img_normalized / log_constant) - 1

        # Chuẩn hóa về [0, 255]
        inverse_log_normalized = (inverse_log_array - inverse_log_array.min()) / (
            inverse_log_array.max() - inverse_log_array.min() + 1e-8
        )
        inverse_log_scaled = (inverse_log_normalized * 255).astype(np.uint8)

        # Tạo ảnh từ array
        inverse_log_image = Image.fromarray(inverse_log_scaled, mode="L")

        # Lưu ảnh
        inverse_log_filename = (
            f"inverse_log_c{log_constant}_b{log_base}_{orig_filename}"
        )
        base_name = os.path.splitext(inverse_log_filename)[0]
        inverse_log_filename = f"{base_name}.png"
        inverse_log_path = os.path.join(OUTPUT_FOLDER, inverse_log_filename)

        inverse_log_image.save(inverse_log_path)

        return jsonify(
            {
                "success": True,
                "inverse_log_filename": inverse_log_filename,
                "constant": log_constant,
                "base": log_base,
            }
        )

    except Exception as e:
        print(f"Error in apply_inverse_log_transform: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


# ===== CHỨC NĂNG 4: BIẾN ĐỔI GAMMA =====


@app.route("/apply_gamma_transform", methods=["POST"])
def apply_gamma_transform():
    """Nâng cao chất lượng ảnh bằng hàm mũ (Gamma): s = c * r^γ"""
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")
        gamma = data.get("gamma", 1.0)
        constant = data.get("constant", 1.0)

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        # Mở ảnh và chuyển sang xám
        image = Image.open(orig_path)
        if image.mode != "L":
            image = image.convert("L")

        # Chuyển thành numpy array và chuẩn hóa về [0, 1]
        img_array = np.array(image, dtype=np.float32)
        img_normalized = img_array / 255.0

        # Áp dụng công thức Gamma: s = c * r^γ
        gamma_array = constant * np.power(img_normalized, gamma)

        # Chuẩn hóa về [0, 255]
        gamma_array = np.clip(gamma_array * 255, 0, 255).astype(np.uint8)

        # Tạo ảnh từ array
        gamma_image = Image.fromarray(gamma_array, mode="L")

        # Lưu ảnh
        gamma_filename = f"gamma_{gamma}_c{constant}_{orig_filename}"
        base_name = os.path.splitext(gamma_filename)[0]
        gamma_filename = f"{base_name}.png"
        gamma_path = os.path.join(OUTPUT_FOLDER, gamma_filename)

        gamma_image.save(gamma_path)

        return jsonify(
            {
                "success": True,
                "gamma_filename": gamma_filename,
                "gamma": gamma,
                "constant": constant,
            }
        )

    except Exception as e:
        print(f"Error in apply_gamma_transform: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


# ===== CHỨC NĂNG 5: KÉO DÃN ĐỘ TƯƠNG PHẢN =====


@app.route("/apply_contrast_stretching", methods=["POST"])
def apply_contrast_stretching():
    """Kéo dãn độ tương phản: s = (r - r_min) / (r_max - r_min) × 255"""
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")
        r_min = data.get("r_min", 0)
        r_max = data.get("r_max", 255)
        s_min = data.get("s_min", 0)
        s_max = data.get("s_max", 255)

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        # Kiểm tra điều kiện hợp lệ
        if r_min >= r_max:
            return jsonify({"success": False, "error": "r_min phải nhỏ hơn r_max"}), 400
        if s_min >= s_max:
            return jsonify({"success": False, "error": "s_min phải nhỏ hơn s_max"}), 400

        # Mở ảnh và chuyển sang xám
        image = Image.open(orig_path)
        if image.mode != "L":
            image = image.convert("L")

        # Chuyển thành numpy array
        img_array = np.array(image, dtype=np.float32)

        # Áp dụng công thức kéo dãn tương phản
        stretched = np.zeros_like(img_array)

        # Xử lý từng vùng
        mask_low = img_array < r_min
        mask_mid = (img_array >= r_min) & (img_array <= r_max)
        mask_high = img_array > r_max

        stretched[mask_low] = s_min
        stretched[mask_mid] = (img_array[mask_mid] - r_min) / (r_max - r_min) * (
            s_max - s_min
        ) + s_min
        stretched[mask_high] = s_max

        # Chuyển về uint8
        stretched = np.clip(stretched, 0, 255).astype(np.uint8)

        # Tạo ảnh từ array
        contrast_image = Image.fromarray(stretched, mode="L")

        # Lưu ảnh
        contrast_filename = (
            f"contrast_r{r_min}-{r_max}_s{s_min}-{s_max}_{orig_filename}"
        )
        base_name = os.path.splitext(contrast_filename)[0]
        contrast_filename = f"{base_name}.png"
        contrast_path = os.path.join(OUTPUT_FOLDER, contrast_filename)

        contrast_image.save(contrast_path)

        return jsonify(
            {
                "success": True,
                "contrast_filename": contrast_filename,
                "r_min": r_min,
                "r_max": r_max,
                "s_min": s_min,
                "s_max": s_max,
            }
        )

    except Exception as e:
        print(f"Error in apply_contrast_stretching: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/auto_contrast_stretching", methods=["POST"])
def auto_contrast_stretching():
    """Tự động tính toán r_min và r_max từ ảnh, sau đó áp dụng kéo dãn về [0, 255]"""
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        # Mở ảnh và chuyển sang xám
        image = Image.open(orig_path)
        if image.mode != "L":
            image = image.convert("L")

        # Chuyển thành numpy array
        img_array = np.array(image, dtype=np.float32)

        # Tự động tính r_min và r_max
        r_min = int(np.min(img_array))
        r_max = int(np.max(img_array))

        # Áp dụng công thức kéo dãn: s = (r - r_min) / (r_max - r_min) × 255
        if r_max > r_min:
            stretched = ((img_array - r_min) / (r_max - r_min) * 255).astype(np.uint8)
        else:
            stretched = img_array.astype(np.uint8)

        # Tạo ảnh từ array
        contrast_image = Image.fromarray(stretched, mode="L")

        # Lưu ảnh
        contrast_filename = f"contrast_auto_r{r_min}-{r_max}_{orig_filename}"
        base_name = os.path.splitext(contrast_filename)[0]
        contrast_filename = f"{base_name}.png"
        contrast_path = os.path.join(OUTPUT_FOLDER, contrast_filename)

        contrast_image.save(contrast_path)

        return jsonify(
            {
                "success": True,
                "contrast_filename": contrast_filename,
                "r_min": r_min,
                "r_max": r_max,
                "s_min": 0,
                "s_max": 255,
            }
        )

    except Exception as e:
        print(f"Error in auto_contrast_stretching: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


# ===== CHỨC NĂNG 6: CẮT MỨC CƯỜNG ĐỘ SÁNG LOẠI 2 =====


@app.route("/apply_piecewise_linear", methods=["POST"])
def apply_piecewise_linear():
    """
    Biến đổi tuyến tính phân đoạn (Piecewise Linear Transformation)
    Chia thành 3 đoạn với 2 điểm góc (r1, s1) và (r2, s2):
    - Đoạn 1: [0, r1] → [0, s1] (nén/giãn vùng tối)
    - Đoạn 2: [r1, r2] → [s1, s2] (kéo dãn vùng quan tâm)
    - Đoạn 3: [r2, 255] → [s2, 255] (nén/giãn vùng sáng)
    """
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")
        r1 = data.get("r1", 70)
        s1 = data.get("s1", 50)
        r2 = data.get("r2", 180)
        s2 = data.get("s2", 200)

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        # Kiểm tra điều kiện hợp lệ
        if r1 >= r2:
            return jsonify({"success": False, "error": "r1 phải nhỏ hơn r2"}), 400

        # Mở ảnh và chuyển sang xám
        image = Image.open(orig_path)
        if image.mode != "L":
            image = image.convert("L")

        # Chuyển thành numpy array
        img_array = np.array(image, dtype=np.float32)

        # Tạo mảng kết quả
        result = np.zeros_like(img_array)

        # Đoạn 1: [0, r1] → [0, s1]
        # Phương trình đường thẳng: s = (s1 / r1) * r
        mask1 = img_array <= r1
        if r1 > 0:
            result[mask1] = (s1 / r1) * img_array[mask1]
        else:
            result[mask1] = 0

        # Đoạn 2: [r1, r2] → [s1, s2]
        # Phương trình đường thẳng: s = s1 + ((s2 - s1) / (r2 - r1)) * (r - r1)
        mask2 = (img_array > r1) & (img_array <= r2)
        if r2 > r1:
            result[mask2] = s1 + ((s2 - s1) / (r2 - r1)) * (img_array[mask2] - r1)
        else:
            result[mask2] = s1

        # Đoạn 3: [r2, 255] → [s2, 255]
        # Phương trình đường thẳng: s = s2 + ((255 - s2) / (255 - r2)) * (r - r2)
        mask3 = img_array > r2
        if r2 < 255:
            result[mask3] = s2 + ((255 - s2) / (255 - r2)) * (img_array[mask3] - r2)
        else:
            result[mask3] = 255

        # Đảm bảo giá trị trong khoảng [0, 255]
        result = np.clip(result, 0, 255).astype(np.uint8)

        # Tạo ảnh từ array
        piecewise_image = Image.fromarray(result, mode="L")

        # Lưu ảnh
        piecewise_filename = f"piecewise_r1{r1}_s1{s1}_r2{r2}_s2{s2}_{orig_filename}"
        base_name = os.path.splitext(piecewise_filename)[0]
        piecewise_filename = f"{base_name}.png"
        piecewise_path = os.path.join(OUTPUT_FOLDER, piecewise_filename)

        piecewise_image.save(piecewise_path)

        return jsonify(
            {
                "success": True,
                "piecewise_filename": piecewise_filename,
                "r1": r1,
                "s1": s1,
                "r2": r2,
                "s2": s2,
                "message": f"Đã áp dụng biến đổi phân đoạn: 3 đoạn với góc ({r1},{s1}) và ({r2},{s2})",
            }
        )

    except Exception as e:
        print(f"Error in apply_piecewise_linear: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


# ===== CHỨC NĂNG CÂN BẰNG HISTOGRAM =====


@app.route("/apply_histogram_equalization", methods=["POST"])
def apply_histogram_equalization():
    """
    Cân bằng Histogram tiêu chuẩn:
    Mục tiêu: Cải thiện chất lượng ảnh có độ tương phản thấp

    Các bước:
    1. Tải ảnh xám có độ tương phản thấp
    2. Xuất ra file txt ma trận ảnh I (ma trận mức xám của ảnh)
    3. Không dùng hàm có sẵn, viết code Python để thực hiện:
       - Bước 1: Thống kê số lượng pixel nk cho từng mức xám rk (từ 0 đến 0-255)
       - Bước 2: Tính hàm phân bố tích lũy (cdf)
       - Bước 3: Tính các mức xám đầu ra sk
       - Bước 4: Tính số lượng pixel cho các mức xám sk đã tìm ở bước 3
       - Bước 5: Vẽ biểu đồ histogram sau cân bằng
    4. Tạo ma trận ảnh mới Inew bằng cách thay thế các giá trị cũ rk bằng các giá trị mới sk
    """
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        # Mở ảnh và chuyển sang xám
        image = Image.open(orig_path)
        if image.mode != "L":
            image = image.convert("L")

        # Chuyển thành numpy array
        img_array = np.array(image, dtype=np.uint8)

        # Bước 1: Thống kê số lượng pixel nk cho từng mức xám rk (0-255)
        histogram = np.zeros(256, dtype=np.int32)
        for pixel_value in img_array.flatten():
            histogram[pixel_value] += 1

        # Xuất ra file txt ma trận ảnh gốc I
        matrix_filename = f"matrix_{orig_filename.split('.')[0]}.txt"
        matrix_path = os.path.join(OUTPUT_FOLDER, matrix_filename)
        with open(matrix_path, "w", encoding="utf-8") as f:
            f.write("=== MA TRẬN ẢNH GỐC I ===\n")
            f.write(f"Kích thước: {img_array.shape[0]}x{img_array.shape[1]}\n\n")
            for row in img_array:
                f.write("[" + " ".join(str(val) for val in row) + "]\n")

        # Bước 2: Tính hàm phân bố tích lũy (CDF)
        total_pixels = img_array.size
        cdf = np.zeros(256, dtype=np.float64)
        cumulative_sum = 0
        for i in range(256):
            cumulative_sum += histogram[i]
            cdf[i] = cumulative_sum / total_pixels

        # Bước 3: Tính các mức xám đầu ra sk
        # sk = round((L - 1) * CDF(rk)) với L = 256
        output_levels = np.zeros(256, dtype=np.uint8)
        for i in range(256):
            output_levels[i] = np.round(255 * cdf[i]).astype(np.uint8)

        # Bước 4: Tạo ma trận ảnh mới Inew bằng cách thay thế rk bằng sk
        img_new = np.zeros_like(img_array)
        for i in range(img_array.shape[0]):
            for j in range(img_array.shape[1]):
                old_value = img_array[i, j]
                img_new[i, j] = output_levels[old_value]

        # Bước 5: Tính số lượng pixel cho các mức xám sk trong ảnh mới
        histogram_equalized = np.zeros(256, dtype=np.int32)
        for pixel_value in img_new.flatten():
            histogram_equalized[pixel_value] += 1

        # Xuất ra file txt ma trận ảnh mới Inew
        new_matrix_filename = f"matrix_equalized_{orig_filename.split('.')[0]}.txt"
        new_matrix_path = os.path.join(OUTPUT_FOLDER, new_matrix_filename)
        with open(new_matrix_path, "w", encoding="utf-8") as f:
            f.write("=== MA TRẬN ẢNH SAU CÂN BẰNG HISTOGRAM Inew ===\n")
            f.write(f"Kích thước: {img_new.shape[0]}x{img_new.shape[1]}\n\n")
            for row in img_new:
                f.write("[" + " ".join(str(val) for val in row) + "]\n")

        # Tạo ảnh từ array
        equalized_image = Image.fromarray(img_new, mode="L")

        # Lưu ảnh
        histogram_filename = f"histogram_eq_{orig_filename}"
        base_name = os.path.splitext(histogram_filename)[0]
        histogram_filename = f"{base_name}.png"
        histogram_path = os.path.join(OUTPUT_FOLDER, histogram_filename)

        equalized_image.save(histogram_path)

        return jsonify(
            {
                "success": True,
                "histogram_filename": histogram_filename,
                "matrix_file": matrix_filename,
                "new_matrix_file": new_matrix_filename,
                "message": "Đã cân bằng histogram và xuất ma trận ra file txt",
            }
        )

    except Exception as e:
        print(f"Error in apply_histogram_equalization: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/get_histogram_data", methods=["POST"])
def get_histogram_data():
    """Lấy dữ liệu histogram để hiển thị"""
    try:
        data = request.get_json()
        orig_filename = data.get("orig_filename")

        if not orig_filename:
            return jsonify({"success": False, "error": "Không có tên file"}), 400

        orig_path = os.path.join(UPLOAD_FOLDER, orig_filename)
        if not os.path.exists(orig_path):
            return jsonify({"success": False, "error": "File không tồn tại"}), 404

        # Mở ảnh và chuyển sang xám
        image = Image.open(orig_path)
        if image.mode != "L":
            image = image.convert("L")

        # Chuyển thành numpy array
        img_array = np.array(image, dtype=np.uint8)

        # Bước 1: Thống kê histogram
        histogram = np.zeros(256, dtype=np.int32)
        for pixel_value in img_array.flatten():
            histogram[pixel_value] += 1

        # Bước 2: Tính CDF
        total_pixels = img_array.size
        cdf = np.zeros(256, dtype=np.float64)
        cumulative_sum = 0
        for i in range(256):
            cumulative_sum += histogram[i]
            cdf[i] = cumulative_sum / total_pixels

        # Bước 3: Tính các mức xám đầu ra
        output_levels = np.zeros(256, dtype=np.uint8)
        for i in range(256):
            output_levels[i] = np.round(255 * cdf[i]).astype(np.uint8)

        # Bước 4: Tính histogram sau cân bằng
        img_new = np.zeros_like(img_array)
        for i in range(img_array.shape[0]):
            for j in range(img_array.shape[1]):
                old_value = img_array[i, j]
                img_new[i, j] = output_levels[old_value]

        histogram_equalized = np.zeros(256, dtype=np.int32)
        for pixel_value in img_new.flatten():
            histogram_equalized[pixel_value] += 1

        return jsonify(
            {
                "success": True,
                "histogram": histogram.tolist(),
                "cdf": cdf.tolist(),
                "output_levels": output_levels.tolist(),
                "histogram_equalized": histogram_equalized.tolist(),
                "total_pixels": int(total_pixels),
            }
        )

    except Exception as e:
        print(f"Error in get_histogram_data: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
