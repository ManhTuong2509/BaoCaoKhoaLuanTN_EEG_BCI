package vn.khoaluan.eegdemo

import android.media.AudioManager
import android.media.ToneGenerator
import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import org.json.JSONObject

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Màn hình hiển thị nhu cầu cho người bệnh: giữ màn hình luôn sáng
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        setContent { MaterialTheme { UngDung() } }
    }
}

private val XANH = Color(0xFF2E7D32)
private val DO = Color(0xFFC62828)
private val VANG = Color(0xFF9A6B00)
private val XAM = Color(0xFF5B6675)

@Composable
fun UngDung(vm: MainViewModel = viewModel()) {
    var tab by rememberSaveable { mutableIntStateOf(0) }
    val cacTab = listOf("🧠" to "Nhu cầu", "🕘" to "Lịch sử", "📡" to "Kết nối")
    Scaffold(
        bottomBar = {
            NavigationBar {
                cacTab.forEachIndexed { i, (bieuTuong, ten) ->
                    NavigationBarItem(
                        selected = tab == i,
                        onClick = { tab = i },
                        icon = { Text(bieuTuong, fontSize = 22.sp) },
                        label = { Text(ten) },
                    )
                }
            }
        },
    ) { pad ->
        Column(Modifier.padding(pad).fillMaxSize()) {
            ThanhKetNoi(vm)
            when (tab) {
                0 -> ManHinhNhuCau(vm)
                1 -> ManHinhLichSu(vm)
                else -> ManHinhKetNoi(vm)
            }
        }
    }
}

@Composable
fun ThanhKetNoi(vm: MainViewModel) {
    val (mau, chu) = when (vm.ketNoi) {
        true -> XANH to "Đã kết nối máy chủ ${vm.diaChi}"
        false -> DO to "Mất kết nối máy chủ ${vm.diaChi}"
        null -> XAM to "Đang kết nối ${vm.diaChi}…"
    }
    Row(
        Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.size(10.dp).background(mau, CircleShape))
        Spacer(Modifier.width(8.dp))
        Text(chu, fontSize = 14.sp, color = XAM)
    }
}

/** Màn hình chính: hiển thị nhu cầu mới nhất bằng biểu tượng lớn và chữ. */
@Composable
fun ManHinhNhuCau(vm: MainViewModel) {
    val kq = vm.moiNhat
    // Chờ khung hình chứa kết quả mới được vẽ xong rồi mới báo cho máy chủ (đo độ trễ hiển thị)
    val loa = remember { runCatching { ToneGenerator(AudioManager.STREAM_NOTIFICATION, 90) }.getOrNull() }
    LaunchedEffect(kq?.id) {
        if (kq != null) {
            withFrameNanos { }
            vm.xacNhanHienThi(kq.id)
            // Âm báo (Bảng 5.1): khẩn cấp → âm báo dài, nhu cầu thường → một tiếng bíp ngắn, "chưa xác định" → im lặng
            when (kq.mucDo) {
                "khan_cap" -> loa?.startTone(ToneGenerator.TONE_CDMA_EMERGENCY_RINGBACK, 2000)
                "chua_xac_dinh" -> Unit
                else -> loa?.startTone(ToneGenerator.TONE_PROP_BEEP, 250)
            }
        }
    }
    val nen = when (kq?.mucDo) {
        "khan_cap" -> Color(0xFFFFEBEE)
        "chua_xac_dinh" -> Color(0xFFFFF8E1)
        else -> Color(0xFFF1F5FB)
    }
    val mauChu = when (kq?.mucDo) {
        "khan_cap" -> DO
        "chua_xac_dinh" -> VANG
        else -> Color(0xFF1B2430)
    }
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = nen)) {
            Column(
                Modifier.fillMaxWidth().padding(vertical = 32.dp, horizontal = 16.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Text(if (kq == null) "⌛" else BIEU_TUONG[kq.bieuTuong] ?: "❓", fontSize = 96.sp, lineHeight = 110.sp)
                Spacer(Modifier.size(8.dp))
                Text(
                    kq?.nhuCau ?: "Đang chờ kết quả",
                    fontSize = 32.sp, lineHeight = 38.sp, fontWeight = FontWeight.Bold,
                    color = mauChu, textAlign = TextAlign.Center,
                )
                if (kq != null) {
                    Spacer(Modifier.size(8.dp))
                    Text(
                        "Lượt thử ${kq.luotThu} · độ tin cậy ${"%.0f".format(kq.doTinCay * 100)}%" +
                            if (kq.hienThi) "" else " · đề nghị thực hiện lại",
                        color = XAM, textAlign = TextAlign.Center,
                    )
                }
            }
        }
        if (kq?.lenhIot == "mo_nhom_lenh") NhomLenhIot(vm)
    }
}

@Composable
fun NhomLenhIot(vm: MainViewModel, coLenhThu: Boolean = false) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("Điều khiển thiết bị (IoT mô phỏng)", fontWeight = FontWeight.Bold)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { vm.guiLenhIot("den", "bat") }, Modifier.weight(1f)) { Text("Bật đèn") }
                OutlinedButton(onClick = { vm.guiLenhIot("den", "tat") }, Modifier.weight(1f)) { Text("Tắt đèn") }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { vm.guiLenhIot("quat", "bat") }, Modifier.weight(1f)) { Text("Bật quạt") }
                OutlinedButton(onClick = { vm.guiLenhIot("quat", "tat") }, Modifier.weight(1f)) { Text("Tắt quạt") }
            }
            if (coLenhThu) {
                OutlinedButton(onClick = { vm.guiLenhIot("tivi", "bat") }, Modifier.fillMaxWidth()) {
                    Text("Gửi lệnh không hợp lệ (kiểm thử từ chối)")
                }
            }
            if (vm.thongBaoIot.isNotEmpty()) Text(vm.thongBaoIot, color = XAM, fontSize = 14.sp)
        }
    }
}

/** Lịch sử các kết quả gần nhất cùng độ trễ hiển thị đo được. */
@Composable
fun ManHinhLichSu(vm: MainViewModel) {
    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 16.dp)) {
        item {
            Row(Modifier.fillMaxWidth().padding(vertical = 8.dp)) {
                Text("#", Modifier.width(40.dp), fontWeight = FontWeight.Bold)
                Text("Nhu cầu", Modifier.weight(1f), fontWeight = FontWeight.Bold)
                Text("Tin cậy", Modifier.width(64.dp), fontWeight = FontWeight.Bold)
                Text("Độ trễ", Modifier.width(76.dp), fontWeight = FontWeight.Bold, textAlign = TextAlign.End)
            }
            HorizontalDivider()
        }
        if (vm.lichSu.isEmpty()) item { Text("Chưa có kết quả nào", Modifier.padding(16.dp), color = XAM) }
        items(vm.lichSu, key = { it.id }) { b ->
            Row(Modifier.fillMaxWidth().padding(vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                Text("${b.id}", Modifier.width(40.dp), color = XAM)
                Text(
                    "${BIEU_TUONG[b.bieuTuong] ?: ""} ${b.nhuCau}", Modifier.weight(1f),
                    color = if (b.mucDo == "khan_cap") DO else if (!b.hienThi) VANG else Color.Unspecified,
                )
                Text("${"%.0f".format(b.doTinCay * 100)}%", Modifier.width(64.dp))
                Text(
                    b.doTreMs?.let { "%.0f ms".format(it) } ?: "–", Modifier.width(76.dp),
                    textAlign = TextAlign.End, color = XAM,
                )
            }
            HorizontalDivider()
        }
    }
}

private fun JSONObject.hien(ten: String): String = if (!has(ten) || isNull(ten)) "–" else get(ten).toString()

/** Cấu hình địa chỉ máy chủ, thống kê độ trễ và trạng thái mô-đun IoT. */
@Composable
fun ManHinhKetNoi(vm: MainViewModel) {
    var nhap by remember { mutableStateOf(vm.diaChi) }
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Địa chỉ máy chủ", fontWeight = FontWeight.Bold)
                OutlinedTextField(
                    value = nhap, onValueChange = { nhap = it }, singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri),
                    modifier = Modifier.fillMaxWidth(),
                )
                Button(onClick = { vm.doiDiaChi(nhap) }) { Text("Áp dụng") }
                Text(
                    "Máy ảo Android: 10.0.2.2 · Điện thoại thật cùng Wi-Fi: địa chỉ IPv4 của máy tính (lệnh ipconfig)",
                    fontSize = 13.sp, color = XAM,
                )
                if (vm.ketNoi == false && vm.loiKetNoi.isNotEmpty()) Text(vm.loiKetNoi, fontSize = 13.sp, color = DO)
            }
        }
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Thống kê máy chủ", fontWeight = FontWeight.Bold)
                val tk = vm.thongKe
                if (tk == null) Text("Chưa có dữ liệu", color = XAM) else {
                    Text("Số kết quả nhận: ${tk.hien("so_ket_qua")} (hiển thị nhu cầu: ${tk.hien("so_hien_thi")})")
                    Text("Số lần xác nhận hiển thị: ${tk.hien("so_xac_nhan")}")
                    Text("Độ trễ hiển thị TB / trung vị / lớn nhất: ${tk.hien("do_tre_tb_ms")} / ${tk.hien("do_tre_trung_vi_ms")} / ${tk.hien("do_tre_max_ms")} ms")
                }
            }
        }
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Mô-đun IoT mô phỏng (cổng 8001)", fontWeight = FontWeight.Bold)
                val iot = vm.trangThaiIot
                if (iot == null) Text("Không kết nối được", color = DO) else {
                    val tt = iot.getJSONObject("trang_thai")
                    Text("Đèn: ${tt.hien("den")} · Quạt: ${tt.hien("quat")}")
                    Text("Lệnh đã nhận: ${iot.hien("tong")} (hợp lệ ${iot.hien("hop_le")}, từ chối ${iot.hien("tu_choi")})")
                }
            }
        }
        NhomLenhIot(vm, coLenhThu = true)
    }
}
