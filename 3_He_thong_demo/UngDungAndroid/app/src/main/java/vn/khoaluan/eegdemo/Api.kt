package vn.khoaluan.eegdemo

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/** Một kết quả nhận dạng do máy chủ REST (mô-đun 4) trả về. */
data class KetQua(
    val id: Int,
    val luotThu: Int,
    val k: Int,
    val doTinCay: Double,
    val hienThi: Boolean,
    val nhuCau: String,
    val bieuTuong: String,
    val mucDo: String,
    val lenhIot: String?,
    val doTreMs: Double?,
)

/** Biểu tượng hiển thị cho từng nhu cầu (khóa trùng với "bieu_tuong" trong bang_anh_xa.json). */
val BIEU_TUONG = mapOf(
    "ly_nuoc" to "🥤",
    "nha_ve_sinh" to "🚻",
    "chuong_bao" to "🔔",
    "bong_den" to "💡",
    "dau_hoi" to "❓",
)

/**
 * Gọi API của máy chủ REST (cổng 8000) và mô-đun IoT mô phỏng (cổng 8001).
 * Trên máy ảo Android, địa chỉ 10.0.2.2 trỏ tới máy tính đang chạy máy ảo.
 */
class Api(var mayChu: String) {

    private val goc get() = "http://$mayChu:8000"
    private val iot get() = "http://$mayChu:8001"

    private suspend fun goi(url: String, phuongThuc: String = "GET", than: JSONObject? = null): String =
        withContext(Dispatchers.IO) {
            val c = URL(url).openConnection() as HttpURLConnection
            c.connectTimeout = 1500
            c.readTimeout = 1500
            c.requestMethod = phuongThuc
            try {
                if (than != null) {
                    c.doOutput = true
                    c.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    c.outputStream.use { it.write(than.toString().toByteArray(Charsets.UTF_8)) }
                }
                val ma = c.responseCode
                val dong = if (ma in 200..299) c.inputStream else c.errorStream
                val noiDung = dong?.bufferedReader(Charsets.UTF_8)?.use { it.readText() } ?: ""
                if (ma !in 200..299) throw IOException("HTTP $ma: $noiDung")
                noiDung
            } finally {
                c.disconnect()
            }
        }

    private fun JSONObject.chuoiHoacNull(ten: String): String? = if (isNull(ten)) null else getString(ten)
    private fun JSONObject.soHoacNull(ten: String): Double? = if (isNull(ten)) null else getDouble(ten)

    private fun docKetQua(o: JSONObject) = KetQua(
        id = o.getInt("id"),
        luotThu = o.getInt("luot_thu"),
        k = o.getInt("k"),
        doTinCay = o.getDouble("do_tin_cay"),
        hienThi = o.getBoolean("hien_thi"),
        nhuCau = o.getString("nhu_cau"),
        bieuTuong = o.getString("bieu_tuong"),
        mucDo = o.getString("muc_do"),
        lenhIot = o.chuoiHoacNull("lenh_iot"),
        doTreMs = o.soHoacNull("do_tre_ms"),
    )

    /** GET /api/moi-nhat – trả về null nếu máy chủ chưa có kết quả nào. */
    suspend fun moiNhat(): KetQua? {
        val o = JSONObject(goi("$goc/api/moi-nhat"))
        return if (o.getBoolean("co_ket_qua")) docKetQua(o) else null
    }

    /** GET /api/lich-su */
    suspend fun lichSu(soLuong: Int = 30): List<KetQua> {
        val a = JSONArray(goi("$goc/api/lich-su?so_luong=$soLuong"))
        return List(a.length()) { docKetQua(a.getJSONObject(it)) }
    }

    /** POST /api/xac-nhan-hien-thi – gọi ngay sau khi kết quả đã được vẽ lên màn hình. */
    suspend fun xacNhanHienThi(id: Int): Double? {
        val o = JSONObject(goi("$goc/api/xac-nhan-hien-thi", "POST",
            JSONObject().put("id", id).put("thiet_bi", "android")))
        return o.soHoacNull("do_tre_ms")
    }

    /** GET /api/thong-ke */
    suspend fun thongKe(): JSONObject = JSONObject(goi("$goc/api/thong-ke"))

    /** POST /api/lenh (cổng 8001). Trả về (phản hồi, thời gian khứ hồi ms). */
    suspend fun guiLenhIot(thietBi: String, hanhDong: String, idKetQua: Int?): Pair<JSONObject, Double> {
        val than = JSONObject().put("thiet_bi", thietBi).put("hanh_dong", hanhDong).put("nguon", "android")
        if (idKetQua != null) than.put("id_ket_qua", idKetQua)
        val t0 = System.nanoTime()
        val o = JSONObject(goi("$iot/api/lenh", "POST", than))
        return o to (System.nanoTime() - t0) / 1e6
    }

    /** GET /api/trang-thai (cổng 8001) */
    suspend fun trangThaiIot(): JSONObject = JSONObject(goi("$iot/api/trang-thai"))
}
