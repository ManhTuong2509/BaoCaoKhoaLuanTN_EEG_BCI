package vn.khoaluan.eegdemo

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.json.JSONObject

/**
 * Giữ trạng thái của ứng dụng và hỏi máy chủ theo chu kỳ (polling) 1 giây.
 * Khi có kết quả mới, màn hình "Nhu cầu" vẽ kết quả rồi gọi [xacNhanHienThi]
 * để máy chủ ghi lại độ trễ từ lúc lưu kết quả đến lúc hiển thị.
 */
class MainViewModel : ViewModel() {

    companion object {
        const val CHU_KY_HOI_MS = 1000L
        const val DIA_CHI_MAC_DINH = "10.0.2.2"   // máy tính chủ, nhìn từ máy ảo Android
    }

    private val api = Api(DIA_CHI_MAC_DINH)

    var diaChi by mutableStateOf(DIA_CHI_MAC_DINH); private set
    var ketNoi by mutableStateOf<Boolean?>(null); private set      // null = đang thử kết nối
    var loiKetNoi by mutableStateOf(""); private set
    var moiNhat by mutableStateOf<KetQua?>(null); private set
    var lichSu by mutableStateOf<List<KetQua>>(emptyList()); private set
    var thongKe by mutableStateOf<JSONObject?>(null); private set
    var trangThaiIot by mutableStateOf<JSONObject?>(null); private set
    var thongBaoIot by mutableStateOf(""); private set

    private var dem = 0

    init {
        viewModelScope.launch {
            while (true) {
                hoiMayChu()
                delay(CHU_KY_HOI_MS)
            }
        }
    }

    fun doiDiaChi(moi: String) {
        diaChi = moi.trim()
        api.mayChu = diaChi
        ketNoi = null
    }

    private suspend fun hoiMayChu() {
        try {
            val kq = api.moiNhat()
            if (kq != null && kq.id != moiNhat?.id) moiNhat = kq
            ketNoi = true
            loiKetNoi = ""
        } catch (e: Exception) {
            ketNoi = false
            loiKetNoi = e.message ?: e.javaClass.simpleName
            return
        }
        // Các thông tin phụ cập nhật thưa hơn (mỗi 3 giây)
        if (dem++ % 3 == 0) capNhatPhu()
    }

    private suspend fun capNhatPhu() {
        runCatching { lichSu = api.lichSu() }
        runCatching { thongKe = api.thongKe() }
        trangThaiIot = runCatching { api.trangThaiIot() }.getOrNull()
    }

    /** Gọi sau khi khung hình chứa kết quả [id] đã được vẽ. */
    fun xacNhanHienThi(id: Int) {
        viewModelScope.launch {
            runCatching { api.xacNhanHienThi(id) }
            runCatching { lichSu = api.lichSu() }
        }
    }

    fun guiLenhIot(thietBi: String, hanhDong: String) {
        viewModelScope.launch {
            thongBaoIot = try {
                val (r, khuHoi) = api.guiLenhIot(thietBi, hanhDong, moiNhat?.id)
                val tt = r.getJSONObject("trang_thai")
                trangThaiIot = runCatching { api.trangThaiIot() }.getOrNull()
                "${r.getString("thong_bao")} · đèn: ${tt.getString("den")}, quạt: ${tt.getString("quat")} · " +
                    "khứ hồi ${"%.0f".format(khuHoi)} ms"
            } catch (e: Exception) {
                "Không kết nối được mô-đun IoT (cổng 8001): ${e.message}"
            }
        }
    }
}
