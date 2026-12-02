package iq.aiden.app

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import iq.aiden.app.auth.RepairCaseApi
import iq.aiden.app.auth.RepairCaseItem
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

@Composable
fun RepairCaseScreen(token: String, make: String, model: String, year: String,
                     engine: String, market: String, trim: String?) {
    val api = remember { RepairCaseApi() }
    val scope = rememberCoroutineScope()
    var items by remember { mutableStateOf<List<RepairCaseItem>>(emptyList()) }
    var selected by remember { mutableStateOf<RepairCaseItem?>(null) }
    var report by remember { mutableStateOf<JSONObject?>(null) }
    var symptoms by remember { mutableStateOf("") }
    var odometer by remember { mutableStateOf("") }
    var dtc by remember { mutableStateOf("") }
    var measureName by remember { mutableStateOf("") }
    var measureValue by remember { mutableStateOf("") }
    var measureUnit by remember { mutableStateOf("") }
    var repair by remember { mutableStateOf("") }
    var verification by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var message by remember { mutableStateOf("") }

    fun runAction(success: String, action: suspend () -> Unit) {
        busy = true; error = ""; message = ""
        scope.launch {
            try { action(); message = success
                items = withContext(Dispatchers.IO) { api.list(token) }
                selected = selected?.let { s -> items.firstOrNull { it.id == s.id } }
            } catch (e: Exception) { error = e.message ?: "تعذر تنفيذ العملية" }
            finally { busy = false }
        }
    }

    LaunchedEffect(token) { runAction("تم تحديث الحالات") { items = withContext(Dispatchers.IO) { api.list(token) } } }
    Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("سجل حالات الإصلاح", style = MaterialTheme.typography.titleLarge)
        Text("السيارة المحددة: $make $model $year — $engine — $market ${trim.orEmpty()}", style = MaterialTheme.typography.bodySmall)
        if (error.isNotBlank()) Text(error, color = MaterialTheme.colorScheme.error)
        if (message.isNotBlank()) Text(message, color = MaterialTheme.colorScheme.primary)
        if (selected == null) {
            OutlinedTextField(symptoms, { symptoms = it }, label = { Text("وصف الأعراض / شكوى الزبون") }, modifier = Modifier.fillMaxWidth(), minLines = 2)
            OutlinedTextField(odometer, { odometer = it.filter(Char::isDigit) }, label = { Text("عداد المسافة km (اختياري)") }, modifier = Modifier.fillMaxWidth())
            Button(onClick = {
                val km = odometer.toLongOrNull()
                if (symptoms.isBlank()) error = "اكتب وصف الأعراض أولاً"
                else runAction("تم إنشاء حالة الإصلاح") {
                    val created = withContext(Dispatchers.IO) { api.create(token, make, model, year.toInt(), engine, market, trim, symptoms, km) }
                    selected = created; symptoms = ""; odometer = ""
                }
            }, enabled = !busy && symptoms.isNotBlank(), modifier = Modifier.fillMaxWidth()) { Text("فتح حالة إصلاح") }
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text("الحالات السابقة", style = MaterialTheme.typography.titleMedium)
                TextButton(onClick = { runAction("تم التحديث") { items = withContext(Dispatchers.IO) { api.list(token) } } }, enabled = !busy) { Text("تحديث") }
            }
            items.forEach { item ->
                Card(Modifier.fillMaxWidth().clickable { selected = item }) {
                    Column(Modifier.padding(12.dp)) {
                        Text(item.vehicle.ifBlank { "سيارة غير معرّفة" }, style = MaterialTheme.typography.titleMedium)
                        Text("الحالة: ${item.status} | ${item.symptoms}", style = MaterialTheme.typography.bodySmall)
                        Text("فتح التفاصيل", color = MaterialTheme.colorScheme.primary)
                    }
                }
            }
        } else {
            val current = selected!!
            Text("${current.vehicle} — ${current.status}", style = MaterialTheme.typography.titleMedium)
            OutlinedButton(onClick = {
                runAction("تم تحميل التقرير الفني") {
                    report = withContext(Dispatchers.IO) { api.report(token, current.id) }
                }
            }, enabled = !busy, modifier = Modifier.fillMaxWidth()) { Text("عرض التقرير الفني الكامل") }
            report?.let { dossier ->
                val case = dossier.optJSONObject("case") ?: JSONObject()
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text("التقرير الفني — ${case.optString("case_status")}", style = MaterialTheme.typography.titleMedium)
                        Text("الأعراض: ${case.optString("reported_symptoms")}")
                        Text("أكواد الأعطال (${dossier.optJSONArray("dtcs")?.length() ?: 0})", style = MaterialTheme.typography.titleSmall)
                        dossier.optJSONArray("dtcs")?.let { rows -> for (i in 0 until rows.length()) {
                            rows.optJSONObject(i)?.let { item -> Text("${item.optString("dtc_code")} — ${item.optString("status")} — ${item.optString("control_module")}", style = MaterialTheme.typography.bodySmall) }
                        } }
                        Text("القياسات (${dossier.optJSONArray("measurements")?.length() ?: 0})", style = MaterialTheme.typography.titleSmall)
                        dossier.optJSONArray("measurements")?.let { rows -> for (i in 0 until rows.length()) {
                            rows.optJSONObject(i)?.let { item -> Text("${item.optString("measurement_name")}: ${item.optString("measured_value")} ${item.optString("unit")}", style = MaterialTheme.typography.bodySmall) }
                        } }
                        Text("إجراءات الإصلاح (${dossier.optJSONArray("actions")?.length() ?: 0})", style = MaterialTheme.typography.titleSmall)
                        dossier.optJSONArray("actions")?.let { rows -> for (i in 0 until rows.length()) {
                            rows.optJSONObject(i)?.let { item -> Text(item.optString("description"), style = MaterialTheme.typography.bodySmall) }
                        } }
                        Text("نتائج التحقق (${dossier.optJSONArray("verifications")?.length() ?: 0})", style = MaterialTheme.typography.titleSmall)
                        dossier.optJSONArray("verifications")?.let { rows -> for (i in 0 until rows.length()) {
                            rows.optJSONObject(i)?.let { item -> Text("${item.optString("result")}: ${item.optString("details")}", style = MaterialTheme.typography.bodySmall) }
                        } }
                        Text("معرّف الحالة: ${case.optString("case_id")}", style = MaterialTheme.typography.labelSmall)
                    }
                }
            }
            Text(current.symptoms)
            OutlinedTextField(dtc, { dtc = it.uppercase() }, label = { Text("كود العطل DTC") }, modifier = Modifier.fillMaxWidth())
            Button(onClick = { runAction("تم تسجيل كود العطل") { withContext(Dispatchers.IO) { api.addDtc(token, current.id, dtc) }; dtc = "" } }, enabled = !busy && dtc.isNotBlank(), modifier = Modifier.fillMaxWidth()) { Text("إضافة DTC") }
            Divider()
            OutlinedTextField(measureName, { measureName = it }, label = { Text("اسم القياس") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(measureValue, { measureValue = it }, label = { Text("القيمة المقاسة") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(measureUnit, { measureUnit = it }, label = { Text("الوحدة (اختياري)") }, modifier = Modifier.fillMaxWidth())
            Button(onClick = { runAction("تم تسجيل القياس") { withContext(Dispatchers.IO) { api.addMeasurement(token, current.id, measureName, measureValue, measureUnit.ifBlank { null }) }; measureName=""; measureValue=""; measureUnit="" } }, enabled = !busy && measureName.isNotBlank() && measureValue.isNotBlank(), modifier = Modifier.fillMaxWidth()) { Text("حفظ القياس") }
            Divider()
            OutlinedTextField(repair, { repair = it }, label = { Text("الإجراء / الإصلاح المنفذ") }, modifier = Modifier.fillMaxWidth(), minLines = 2)
            Button(onClick = { runAction("تم تسجيل إجراء الإصلاح") { withContext(Dispatchers.IO) { api.addAction(token, current.id, repair) }; repair="" } }, enabled = !busy && repair.isNotBlank(), modifier = Modifier.fillMaxWidth()) { Text("تسجيل الإصلاح") }
            Divider()
            OutlinedTextField(verification, { verification = it }, label = { Text("تفاصيل التحقق بعد الإصلاح") }, modifier = Modifier.fillMaxWidth(), minLines = 2)
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { runAction("تم تسجيل نجاح التحقق") { withContext(Dispatchers.IO) { api.addVerification(token, current.id, "passed", verification) }; verification="" } }, enabled = !busy && verification.isNotBlank() && current.status in setOf("in_repair", "verification_pending"), modifier = Modifier.weight(1f)) { Text("تحقق ناجح") }
                OutlinedButton(onClick = { runAction("تم تسجيل فشل التحقق") { withContext(Dispatchers.IO) { api.addVerification(token, current.id, "failed", verification) }; verification="" } }, enabled = !busy && verification.isNotBlank() && current.status in setOf("in_repair", "verification_pending"), modifier = Modifier.weight(1f)) { Text("فشل") }
            }
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { runAction("تم تحديث حالة الإصلاح") { withContext(Dispatchers.IO) { api.transition(token, current.id, "in_repair") } } }, enabled = !busy && current.status == "open", modifier = Modifier.weight(1f)) { Text("بدء الإصلاح") }
                Button(onClick = { runAction("تم إرسال الحالة للتحقق") { withContext(Dispatchers.IO) { api.transition(token, current.id, "verification_pending") } } }, enabled = !busy && current.status == "in_repair", modifier = Modifier.weight(1f)) { Text("بانتظار التحقق") }
            }
            Button(onClick = { runAction("تم إغلاق الحالة") { withContext(Dispatchers.IO) { api.transition(token, current.id, "closed") } } }, enabled = !busy && current.status == "verification_pending", modifier = Modifier.fillMaxWidth()) { Text("إغلاق الحالة بعد نجاح التحقق") }
            TextButton(onClick = { selected = null; report = null; error=""; message="" }, enabled = !busy) { Text("رجوع إلى قائمة الحالات") }
        }
        if (busy) LinearProgressIndicator(Modifier.fillMaxWidth())
        Text("تنبيه: تسجيل الكود لا يعني أن القطعة تالفة. الإغلاق يخضع لتحقق الخادم من إجراء الإصلاح ونتيجة ناجحة.", style = MaterialTheme.typography.bodySmall)
    }
}
