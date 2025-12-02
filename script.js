// Biến global
let originalFilename = "";
let hasAlphaChannel = false;
let currentMatrix = null;

function setOriginalFilename(filename) {
  originalFilename = filename;
  console.log("Original filename set to:", originalFilename);

  if (filename && filename !== "") {
    checkAlphaChannel(filename);
  }

  updateButtonStates();
}

function checkAlphaChannel(filename) {
  fetch("/check_alpha", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: filename,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Alpha channel check:", data);
      hasAlphaChannel = data.has_alpha;

      const alphaInfo = document.getElementById("alphaInfo");
      const alphaWarning = document.getElementById("alphaWarning");
      const alphaBtn = document.getElementById("alphaBtn");

      if (alphaInfo) {
        if (hasAlphaChannel) {
          alphaInfo.innerHTML = `✅ <strong>Ảnh có kênh Alpha</strong> (${data.mode} - ${data.channels} kênh)`;
          alphaInfo.style.color = "#28a745";
          if (alphaWarning) alphaWarning.style.display = "none";
          if (alphaBtn) alphaBtn.disabled = false;
        } else {
          alphaInfo.innerHTML = `ℹ️ Ảnh không có kênh Alpha (${data.mode} - ${data.channels} kênh)`;
          alphaInfo.style.color = "#6c757d";
          if (alphaWarning) alphaWarning.style.display = "block";
          if (alphaBtn) alphaBtn.disabled = true;
        }
      }
    })
    .catch((error) => {
      console.error("Error checking alpha channel:", error);
    });
}

function updateButtonStates() {
  const hasImage = originalFilename && originalFilename !== "";

  const thresholdSlider = document.getElementById("threshold");
  const binaryBtn = document.getElementById("binaryBtn");
  if (thresholdSlider) thresholdSlider.disabled = !hasImage;
  if (binaryBtn) binaryBtn.disabled = !hasImage;

  const channelButtons = document.querySelectorAll(
    ".channel-buttons-vertical .btn"
  );
  channelButtons.forEach((btn) => {
    btn.disabled = !hasImage;
  });

  const alphaBtn = document.getElementById("alphaBtn");
  if (alphaBtn) {
    alphaBtn.disabled = !hasImage;
  }

  console.log("Buttons state updated. Has image:", hasImage);
}

function updateThreshold(value) {
  document.getElementById("thresholdValue").textContent = value;
}

// TAB SWITCHING
function switchTab(tabName) {
  // Ẩn tất cả tab content
  const contents = document.querySelectorAll(".tab-content");
  contents.forEach((content) => {
    content.classList.remove("active");
  });

  // Xóa active từ tất cả button
  const buttons = document.querySelectorAll(".tab-btn");
  buttons.forEach((btn) => {
    btn.classList.remove("active");
  });

  // Hiển thị tab được chọn
  const tabContent = document.getElementById(tabName + "Tab");
  if (tabContent) {
    tabContent.classList.add("active");
  }

  // Active button được chọn
  event.target.classList.add("active");
}

// ===== CHỨC NĂNG ẢNH =====

function convertToBinary() {
  console.log("convertToBinary called, originalFilename:", originalFilename);

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const threshold = document.getElementById("threshold").value;
  const btn = document.getElementById("binaryBtn");
  const outputImage = document.getElementById("outputImage");

  btn.disabled = true;
  btn.textContent = "Đang xử lý...";

  fetch("/convert_binary", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
      threshold: parseInt(threshold),
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Response:", data);

      if (data.success) {
        const timestamp = new Date().getTime();
        if (outputImage) {
          outputImage.src = `/img_output/${data.binary_filename}?t=${timestamp}`;
        } else {
          const frame3 = document.querySelector(".frame-3");
          frame3.innerHTML = `
            <div class="frame-title">KHUNG 3 - Ảnh đầu ra</div>
            <img src="/img_output/${data.binary_filename}?t=${timestamp}" alt="Ảnh nhị phân" id="outputImage" />
          `;
        }
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = "Áp dụng nhị phân hóa";
    });
}

function extractChannel(channelName) {
  console.log("extractChannel called, channel:", channelName);

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const buttons = document.querySelectorAll(".channel-buttons-vertical .btn");
  let clickedBtn = null;

  buttons.forEach((btn) => {
    if (btn.textContent.toLowerCase().includes(channelName)) {
      clickedBtn = btn;
    }
  });

  if (clickedBtn) {
    clickedBtn.disabled = true;
    const originalText = clickedBtn.textContent;
    clickedBtn.textContent = "Đang xử lý...";

    var resetButton = function () {
      clickedBtn.disabled = false;
      clickedBtn.textContent = originalText;
    };
  }

  fetch("/extract_channel", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
      channel: channelName,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Response:", data);

      if (data.success) {
        const timestamp = new Date().getTime();
        const outputImage = document.getElementById("outputImage");

        if (outputImage) {
          outputImage.src = `/img_output/${data.channel_filename}?t=${timestamp}`;
          outputImage.alt = `Kênh màu ${channelName}`;
        } else {
          const frame3 = document.querySelector(".frame-3");
          frame3.innerHTML = `
            <div class="frame-title">KHUNG 3 - Ảnh đầu ra</div>
            <img src="/img_output/${data.channel_filename}?t=${timestamp}" 
                 alt="Kênh màu ${channelName}" 
                 id="outputImage" />
          `;
        }
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      if (clickedBtn) {
        resetButton();
      }
    });
}

function extractAlphaChannel() {
  console.log("extractAlphaChannel called");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  if (!hasAlphaChannel) {
    alert("Ảnh này không có kênh Alpha (không có vùng trong suốt)!");
    return;
  }

  const alphaBtn = document.getElementById("alphaBtn");
  const originalText = alphaBtn.textContent;

  alphaBtn.disabled = true;
  alphaBtn.textContent = "Đang xử lý...";

  fetch("/extract_alpha", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Response:", data);

      if (data.success) {
        const timestamp = new Date().getTime();
        const outputImage = document.getElementById("outputImage");

        if (outputImage) {
          outputImage.src = `/img_output/${data.alpha_filename}?t=${timestamp}`;
          outputImage.alt = "Kênh Alpha";
        } else {
          const frame3 = document.querySelector(".frame-3");
          frame3.innerHTML = `
            <div class="frame-title">KHUNG 3 - Ảnh đầu ra</div>
            <img src="/img_output/${data.alpha_filename}?t=${timestamp}" 
                 alt="Kênh Alpha" 
                 id="outputImage" />
          `;
        }
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      alphaBtn.disabled = false;
      alphaBtn.textContent = originalText;
    });
}

function calculateStats() {
  console.log("calculateStats called for image");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const statsBtn = document.getElementById("statsBtn");
  const statsContainer = document.getElementById("statsContainer");
  const originalText = statsBtn.textContent;

  statsBtn.disabled = true;
  statsBtn.textContent = "Đang tính toán...";

  fetch("/calculate_stats", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Stats response:", data);

      if (data.success) {
        document.getElementById("brightnessStat").textContent = data.brightness;
        document.getElementById("contrastStat").textContent = data.contrast;
        document.getElementById("entropyStat").textContent = data.entropy;
        document.getElementById("sharpnessStat").textContent = data.sharpness;

        statsContainer.style.display = "block";
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      statsBtn.disabled = false;
      statsBtn.textContent = originalText;
    });
}

// ===== CHỨC NĂNG MA TRẬN =====

function loadMatrix() {
  const input = document.getElementById("matrixInput").value;

  if (!input.trim()) {
    alert("Vui lòng nhập ma trận!");
    return;
  }

  fetch("/load_matrix", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      matrix_input: input,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.success) {
        currentMatrix = data.matrix;
        displayMatrix(data.matrix, "Ma trận đã tải");
        alert(`✅ Tải ma trận ${data.rows}x${data.cols} thành công!`);
      } else {
        alert("❌ Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      alert("Lỗi kết nối: " + error);
    });
}

function loadDefaultMatrix() {
  fetch("/load_default_matrix", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.success) {
        currentMatrix = data.matrix;
        displayMatrix(data.matrix, "Ma trận mặc định M (10x10)");
        alert("✅ Tải ma trận mặc định thành công!");
      } else {
        alert("❌ Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      alert("Lỗi kết nối: " + error);
    });
}

function calculateMatrixStats() {
  if (!currentMatrix) {
    alert("Vui lòng tải ma trận trước!");
    return;
  }

  const btn = document.getElementById("matrixStatsBtn");
  const originalText = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Đang tính...";

  fetch("/calculate_matrix_stats", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.success) {
        displayMatrixStats(data.stats);
      } else {
        alert("❌ Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = originalText;
    });
}

function calculateSubmatrix(type) {
  if (!currentMatrix) {
    alert("Vui lòng tải ma trận trước!");
    return;
  }

  fetch("/calculate_submatrix", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      type: type,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.success) {
        console.log("Submatrix data:", data);
        displayMatrix(data.submatrix, `Ma trận ${data.submatrix_name}`);
        displayMatrixStats(data.stats, `Thống kê ${data.submatrix_name}`);
      } else {
        alert("❌ Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      alert("Lỗi kết nối: " + error);
    });
}

function displayMatrix(matrix, title) {
  const display = document.getElementById("matrixDisplay");
  const content = document.getElementById("matrixContent");

  let matrixStr = matrix.map((row) => "[" + row.join(" ") + "]").join("\n");

  content.textContent = matrixStr;
  display.style.display = "block";
}

function displayMatrixStats(stats, title = "Thống kê") {
  const container = document.getElementById("matrixStatsContainer");

  document.getElementById("matrixBrightness").textContent = stats.brightness;
  document.getElementById("matrixContrast").textContent = stats.contrast;
  document.getElementById("matrixEntropy").textContent = stats.entropy;
  document.getElementById("matrixSharpness").textContent = stats.sharpness;

  container.style.display = "block";
}
// Thêm hàm này vào script.js, trong phần CHỨ​C NĂNG MA TRẬN

function extractMatrixFromImage() {
  console.log("extractMatrixFromImage called");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const btn = document.getElementById("extractMatrixBtn");
  const originalText = btn.textContent;

  btn.disabled = true;
  btn.textContent = "Đang trích xuất...";

  const maxSize = parseInt(document.getElementById("matrixMaxSize").value);

  fetch("/extract_matrix_from_image", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
      max_size: maxSize,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Extract matrix response:", data);

      if (data.success) {
        currentMatrix = data.matrix;

        // Hiển thị ma trận
        displayMatrix(
          data.matrix,
          `Ma trận từ ảnh (${data.rows}x${data.cols})`
        );

        // Hiển thị thống kê
        displayMatrixStats(data.stats, "Thống kê ma trận từ ảnh");

        alert(
          `✅ ${data.message}\nĐộ sáng: ${data.stats.brightness}\nĐộ tương phản: ${data.stats.contrast}`
        );
      } else {
        alert("❌ Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = originalText;
    });
}

function updateMatrixSize(value) {
  document.getElementById("matrixSizeValue").textContent = value;
}

// Khởi tạo
document.addEventListener("DOMContentLoaded", function () {
  let timeoutId;
  const thresholdSlider = document.getElementById("threshold");
  if (thresholdSlider) {
    thresholdSlider.addEventListener("input", function (e) {
      updateThreshold(e.target.value);
      clearTimeout(timeoutId);
      timeoutId = setTimeout(() => {
        if (originalFilename && originalFilename !== "") {
          convertToBinary();
        }
      }, 500);
    });
  }
});
// Thêm vào cuối file script.js

// ===== CHỨC NĂNG ẢNH ÂM BẢN =====

function convertToNegative() {
  console.log("convertToNegative called");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const btn = document.getElementById("negativeBtn");
  const originalText = btn.textContent;

  btn.disabled = true;
  btn.textContent = "Đang xử lý...";

  fetch("/convert_negative", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Negative response:", data);

      if (data.success) {
        const timestamp = new Date().getTime();
        const outputImage = document.getElementById("outputImage");

        if (outputImage) {
          outputImage.src = `/img_output/${data.negative_filename}?t=${timestamp}`;
          outputImage.alt = "Ảnh âm bản";
        } else {
          const frame3 = document.querySelector(".frame-3");
          frame3.innerHTML = `
            <div class="frame-title">KHUNG 3 - Ảnh đầu ra</div>
            <img src="/img_output/${data.negative_filename}?t=${timestamp}" 
                 alt="Ảnh âm bản" 
                 id="outputImage" />
          `;
        }
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = originalText;
    });
}

// ===== CHỨC NĂNG BIẾN ĐỔI LOGARIT =====

function updateLogConstant(value) {
  document.getElementById("logConstantValue").textContent = value;
}

function updateLogBase(value) {
  document.getElementById("logBaseValue").textContent = value;
}

function applyLogTransform() {
  console.log("applyLogTransform called");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const logConstant = parseFloat(document.getElementById("logConstant").value);
  const logBase = parseFloat(document.getElementById("logBase").value);
  const btn = document.getElementById("logBtn");
  const originalText = btn.textContent;

  btn.disabled = true;
  btn.textContent = "Đang xử lý...";

  fetch("/apply_log_transform", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
      log_constant: logConstant,
      log_base: logBase,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Log transform response:", data);

      if (data.success) {
        const timestamp = new Date().getTime();
        const outputImage = document.getElementById("outputImage");

        if (outputImage) {
          outputImage.src = `/img_output/${data.log_filename}?t=${timestamp}`;
          outputImage.alt = "Ảnh sau biến đổi Logarit";
        } else {
          const frame3 = document.querySelector(".frame-3");
          frame3.innerHTML = `
            <div class="frame-title">KHUNG 3 - Ảnh đầu ra</div>
            <img src="/img_output/${data.log_filename}?t=${timestamp}" 
                 alt="Ảnh sau biến đổi Logarit" 
                 id="outputImage" />
          `;
        }
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = originalText;
    });
}

// ===== CHỨC NĂNG BIẾN ĐỔI LOGARIT NGƯỢC =====

function applyInverseLogTransform() {
  console.log("applyInverseLogTransform called");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const logConstant = parseFloat(document.getElementById("logConstant").value);
  const logBase = parseFloat(document.getElementById("logBase").value);
  const btn = document.getElementById("inverseLogBtn");
  const originalText = btn.textContent;

  btn.disabled = true;
  btn.textContent = "Đang xử lý...";

  fetch("/apply_inverse_log_transform", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
      log_constant: logConstant,
      log_base: logBase,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Inverse log transform response:", data);

      if (data.success) {
        const timestamp = new Date().getTime();
        const outputImage = document.getElementById("outputImage");

        if (outputImage) {
          outputImage.src = `/img_output/${data.inverse_log_filename}?t=${timestamp}`;
          outputImage.alt = "Ảnh sau biến đổi Logarit ngược";
        } else {
          const frame3 = document.querySelector(".frame-3");
          frame3.innerHTML = `
            <div class="frame-title">KHUNG 3 - Ảnh đầu ra</div>
            <img src="/img_output/${data.inverse_log_filename}?t=${timestamp}" 
                 alt="Ảnh sau biến đổi Logarit ngược" 
                 id="outputImage" />
          `;
        }
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = originalText;
    });
}

// ===== CHỨC NĂNG BIẾN ĐỔI GAMMA =====

function updateGamma(value) {
  document.getElementById("gammaDisplayValue").textContent = value;
}

function updateGammaConstant(value) {
  document.getElementById("gammaConstantValue").textContent = value;
}

function applyGammaTransform() {
  console.log("applyGammaTransform called");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const gamma = parseFloat(document.getElementById("gammaValue").value);
  const constant = parseFloat(document.getElementById("gammaConstant").value);
  const btn = document.getElementById("gammaBtn");
  const originalText = btn.textContent;

  btn.disabled = true;
  btn.textContent = "Đang xử lý...";

  fetch("/apply_gamma_transform", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
      gamma: gamma,
      constant: constant,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Gamma transform response:", data);

      if (data.success) {
        const timestamp = new Date().getTime();
        const outputImage = document.getElementById("outputImage");

        if (outputImage) {
          outputImage.src = `/img_output/${data.gamma_filename}?t=${timestamp}`;
          outputImage.alt = "Ảnh sau biến đổi Gamma";
        } else {
          const frame3 = document.querySelector(".frame-3");
          frame3.innerHTML = `
            <div class="frame-title">KHUNG 3 - Ảnh đầu ra</div>
            <img src="/img_output/${data.gamma_filename}?t=${timestamp}" 
                 alt="Ảnh sau biến đổi Gamma" 
                 id="outputImage" />
          `;
        }
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = originalText;
    });
}
// ===== CHỨC NĂNG KÉO DÃN ĐỘ TƯƠNG PHẢN =====

// Hàm cập nhật giá trị hiển thị slider (4 hàm)
function updateContrastRmin(value) {
  document.getElementById("contrastRminValue").textContent = value;
}

function updateContrastRmax(value) {
  document.getElementById("contrastRmaxValue").textContent = value;
}

function updateContrastSmin(value) {
  document.getElementById("contrastSminValue").textContent = value;
}

function updateContrastSmax(value) {
  document.getElementById("contrastSmaxValue").textContent = value;
}

// Hàm áp dụng kéo dãn tương phản thủ công
function applyContrastStretching() {
  console.log("applyContrastStretching called");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const rMin = parseInt(document.getElementById("contrastRmin").value);
  const rMax = parseInt(document.getElementById("contrastRmax").value);
  const sMin = parseInt(document.getElementById("contrastSmin").value);
  const sMax = parseInt(document.getElementById("contrastSmax").value);

  // Kiểm tra điều kiện hợp lệ
  if (rMin >= rMax) {
    alert("r_min phải nhỏ hơn r_max!");
    return;
  }

  if (sMin >= sMax) {
    alert("s_min phải nhỏ hơn s_max!");
    return;
  }

  const btn = document.getElementById("contrastBtn");
  const originalText = btn.textContent;

  btn.disabled = true;
  btn.textContent = "Đang xử lý...";

  fetch("/apply_contrast_stretching", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
      r_min: rMin,
      r_max: rMax,
      s_min: sMin,
      s_max: sMax,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Contrast stretching response:", data);

      if (data.success) {
        const timestamp = new Date().getTime();
        const outputImage = document.getElementById("outputImage");

        if (outputImage) {
          outputImage.src = `/img_output/${data.contrast_filename}?t=${timestamp}`;
          outputImage.alt = "Ảnh sau kéo dãn tương phản";
        } else {
          const frame3 = document.querySelector(".frame-3");
          frame3.innerHTML = `
            <div class="frame-title">KHUNG 3 - Ảnh đầu ra</div>
            <img src="/img_output/${data.contrast_filename}?t=${timestamp}" 
                 alt="Ảnh sau kéo dãn tương phản" 
                 id="outputImage" />
          `;
        }
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = originalText;
    });
}

// Hàm tự động tính toán [r_min, r_max] và áp dụng
function autoContrastStretching() {
  console.log("autoContrastStretching called");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const btn = document.getElementById("autoContrastBtn");
  const originalText = btn.textContent;

  btn.disabled = true;
  btn.textContent = "Đang phân tích...";

  fetch("/auto_contrast_stretching", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Auto contrast response:", data);

      if (data.success) {
        // Cập nhật các slider với giá trị tự động tính
        document.getElementById("contrastRmin").value = data.r_min;
        document.getElementById("contrastRmax").value = data.r_max;
        updateContrastRmin(data.r_min);
        updateContrastRmax(data.r_max);

        // Hiển thị ảnh kết quả
        const timestamp = new Date().getTime();
        const outputImage = document.getElementById("outputImage");

        if (outputImage) {
          outputImage.src = `/img_output/${data.contrast_filename}?t=${timestamp}`;
          outputImage.alt = "Ảnh sau kéo dãn tự động";
        } else {
          const frame3 = document.querySelector(".frame-3");
          frame3.innerHTML = `
            <div class="frame-title">KHUNG 3 - Ảnh đầu ra</div>
            <img src="/img_output/${data.contrast_filename}?t=${timestamp}" 
                 alt="Ảnh sau kéo dãn tự động" 
                 id="outputImage" />
          `;
        }

        alert(
          `✅ Đã tự động tính toán:\nr_min = ${data.r_min}\nr_max = ${data.r_max}\nÁp dụng kéo dãn: [${data.r_min}, ${data.r_max}] → [0, 255]`
        );
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = originalText;
    });
}
// ===== CHỨC NĂNG CÂN BẰNG HISTOGRAM =====

function applyHistogramEqualization() {
  console.log("applyHistogramEqualization called");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const btn = document.getElementById("histogramBtn");
  const originalText = btn.textContent;

  btn.disabled = true;
  btn.textContent = "Đang xử lý...";

  fetch("/apply_histogram_equalization", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Histogram equalization response:", data);

      if (data.success) {
        const timestamp = new Date().getTime();
        const outputImage = document.getElementById("outputImage");

        if (outputImage) {
          outputImage.src = `/img_output/${data.histogram_filename}?t=${timestamp}`;
          outputImage.alt = "Ảnh sau cân bằng Histogram";
        } else {
          const frame3 = document.querySelector(".frame-3");
          frame3.innerHTML = `
            <div class="frame-title">KHUNG 3 - Ảnh đầu ra</div>
            <img src="/img_output/${data.histogram_filename}?t=${timestamp}" 
                 alt="Ảnh sau cân bằng Histogram" 
                 id="outputImage" />
          `;
        }
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = originalText;
    });
}

function showHistogramData() {
  console.log("showHistogramData called");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const btn = document.getElementById("showHistogramBtn");
  const originalText = btn.textContent;

  btn.disabled = true;
  btn.textContent = "Đang tính toán...";

  fetch("/get_histogram_data", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Histogram data response:", data);

      if (data.success) {
        displayHistogramData(data);
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = originalText;
    });
}

function displayHistogramData(data) {
  const display = document.getElementById("histogramDisplay");
  const beforeChart = document.getElementById("histogramBefore");
  const afterChart = document.getElementById("histogramAfter");

  // Tạo bảng histogram trước xử lý
  let beforeHTML = createHistogramTable(data.histogram, "Trước xử lý");
  beforeChart.innerHTML = beforeHTML;

  // Tạo bảng histogram sau xử lý
  let afterHTML = createHistogramTable(data.histogram_equalized, "Sau xử lý");
  afterChart.innerHTML = afterHTML;

  display.style.display = "block";
}

function createHistogramTable(histogram, title) {
  // Tìm giá trị max để chuẩn hóa chiều cao cột
  let maxValue = Math.max(...histogram);

  // Lọc chỉ lấy các giá trị khác 0
  let nonZeroValues = [];
  for (let i = 0; i < histogram.length; i++) {
    if (histogram[i] > 0) {
      nonZeroValues.push({ level: i, count: histogram[i] });
    }
  }

  // Tạo biểu đồ histogram dạng cột
  let html = '<div class="histogram-chart-container">';

  // Vẽ các cột histogram
  html += '<div class="histogram-bars">';

  for (let item of nonZeroValues) {
    let barHeight = (item.count / maxValue) * 200; // Chiều cao tối đa 200px
    let barColor = `hsl(${200 + (item.level / 255) * 60}, 70%, 50%)`; // Gradient màu xanh

    html += '<div class="histogram-bar-container">';
    html += `<div class="histogram-bar-vertical" style="height: ${barHeight}px; background: ${barColor};" title="Mức ${item.level}: ${item.count} pixels"></div>`;
    html += `<div class="histogram-label">${item.level}</div>`;
    html += "</div>";
  }

  html += "</div>"; // Kết thúc histogram-bars

  // Thêm thống kê tổng quan
  let totalPixels = histogram.reduce((a, b) => a + b, 0);
  let uniqueLevels = nonZeroValues.length;
  let avgPixelsPerLevel = (totalPixels / uniqueLevels).toFixed(2);

  html += '<div class="histogram-stats">';
  html += '<div class="histogram-stats-item">';
  html += "<span>Tổng số pixel:</span>";
  html += `<span class="histogram-stats-value">${totalPixels}</span>`;
  html += "</div>";
  html += '<div class="histogram-stats-item">';
  html += "<span>Số mức xám có pixel:</span>";
  html += `<span class="histogram-stats-value">${uniqueLevels} / 256</span>`;
  html += "</div>";
  html += '<div class="histogram-stats-item">';
  html += "<span>Trung bình pixel/mức:</span>";
  html += `<span class="histogram-stats-value">${avgPixelsPerLevel}</span>`;
  html += "</div>";
  html += '<div class="histogram-stats-item">';
  html += "<span>Mức có nhiều pixel nhất:</span>";
  html += `<span class="histogram-stats-value">${histogram.indexOf(
    maxValue
  )} (${maxValue} pixels)</span>`;
  html += "</div>";
  html += "</div>";

  html += "</div>"; // Kết thúc histogram-chart-container

  return html;
}
// ===== CHỨC NĂNG CẮT MỨC CƯỜNG ĐỘ SÁNG LOẠI 2 =====

// Hàm cập nhật giá trị hiển thị slider (4 hàm)
function updatePwR1(value) {
  document.getElementById("pwR1Value").textContent = value;
}

function updatePwS1(value) {
  document.getElementById("pwS1Value").textContent = value;
}

function updatePwR2(value) {
  document.getElementById("pwR2Value").textContent = value;
}

function updatePwS2(value) {
  document.getElementById("pwS2Value").textContent = value;
}

// Hàm áp dụng biến đổi tuyến tính phân đoạn
function applyPiecewiseLinear() {
  console.log("applyPiecewiseLinear called");

  if (!originalFilename || originalFilename === "") {
    alert("Vui lòng tải ảnh lên trước!");
    return;
  }

  const r1 = parseInt(document.getElementById("pwR1").value);
  const s1 = parseInt(document.getElementById("pwS1").value);
  const r2 = parseInt(document.getElementById("pwR2").value);
  const s2 = parseInt(document.getElementById("pwS2").value);

  // Kiểm tra điều kiện hợp lệ
  if (r1 >= r2) {
    alert("r1 phải nhỏ hơn r2!");
    return;
  }

  const btn = document.getElementById("piecewiseBtn");
  const originalText = btn.textContent;

  btn.disabled = true;
  btn.textContent = "Đang xử lý...";

  fetch("/apply_piecewise_linear", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      orig_filename: originalFilename,
      r1: r1,
      s1: s1,
      r2: r2,
      s2: s2,
    }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Piecewise linear response:", data);

      if (data.success) {
        const timestamp = new Date().getTime();
        const outputImage = document.getElementById("outputImage");

        if (outputImage) {
          outputImage.src = `/img_output/${data.piecewise_filename}?t=${timestamp}`;
          outputImage.alt = "Ảnh sau biến đổi phân đoạn";
        } else {
          const frame3 = document.querySelector(".frame-3");
          frame3.innerHTML = `
            <div class="frame-title">KHUNG 3 - Ảnh đầu ra</div>
            <img src="/img_output/${data.piecewise_filename}?t=${timestamp}" 
                 alt="Ảnh sau biến đổi phân đoạn" 
                 id="outputImage" />
          `;
        }
      } else {
        alert("Lỗi: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Fetch error:", error);
      alert("Lỗi kết nối: " + error);
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = originalText;
    });
}
