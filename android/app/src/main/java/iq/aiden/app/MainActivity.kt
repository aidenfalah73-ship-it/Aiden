package iq.aiden.app

import androidx.compose.ui.platform.LocalContext

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import iq.aiden.app.auth.ApiConfigurationException
import kotlinx.coroutines.delay
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.foundation.Image
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import iq.aiden.app.auth.ApiFailure
import iq.aiden.app.auth.AuthApi
import iq.aiden.app.auth.AdminReviewApi
import iq.aiden.app.auth.AdminDtcReviewApi
import iq.aiden.app.auth.DtcApi
import iq.aiden.app.auth.DtcRecord
import iq.aiden.app.auth.OfflineVehicleCatalog
import iq.aiden.app.auth.CorrectionProposal
import iq.aiden.app.auth.CorrectionSubmission
import iq.aiden.app.auth.SourceDocument
import iq.aiden.app.auth.TokenVault
import iq.aiden.app.auth.VehicleApi
import iq.aiden.app.auth.VehicleEcuOption
import iq.aiden.app.auth.WithdrawalSyncClient
import iq.aiden.app.auth.WithdrawalSyncScheduler
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Serialize any database value as one valid JSON literal, including quoted strings and null. */
private fun jsonLiteral(value: Any?): String {
    val wrapped = value ?: org.json.JSONObject.NULL
    val array = org.json.JSONArray().put(wrapped).toString()
    return array.substring(1, array.length - 1)
}

class MainActivity : ComponentActivity() {
    @Composable
    private fun AidenEntryScreen() {
        var splashFinished by remember { mutableStateOf(false) }
        LaunchedEffect(Unit) {
            delay(1800)
            splashFinished = true
        }
        if (splashFinished) {
            AidenAuthScreen()
        } else {
            MaterialTheme(colorScheme = darkColorScheme(primary = Color(0xFF9BB7D4))) {
                Surface(Modifier.fillMaxSize(), color = Color(0xFF101820)) {
                    Column(
                        Modifier.fillMaxSize().padding(24.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.Center
                    ) {
                        Image(
                            painter = painterResource(id = iq.aiden.app.R.drawable.aiden_e34_front),
                            contentDescription = "BMW E34 classic sedan",
                            modifier = Modifier.fillMaxWidth().height(190.dp),
                            contentScale = ContentScale.Fit
                        )
                        Spacer(Modifier.height(22.dp))
                        Text("AIDEN", style = MaterialTheme.typography.displaySmall,
                            fontWeight = FontWeight.Bold, color = Color(0xFFE5EAF0))
                        Text("AIDEN Project – Iraq", style = MaterialTheme.typography.bodyMedium,
                            color = Color(0xFF9BB7D4))
                    }
                }
            }
        }
    }
    
    
    private lateinit var vault: TokenVault
    private val api = AuthApi()
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        vault = TokenVault(this)
        if (!vault.read().isNullOrBlank()) WithdrawalSyncScheduler.schedule(this)
        setContent { AidenEntryScreen() }
    }

    @Composable private fun AidenAuthScreen() {
        var registerMode by remember { mutableStateOf(false) }
        var identifier by remember { mutableStateOf("") }
        var email by remember { mutableStateOf("") }
        var username by remember { mutableStateOf("") }
        var displayName by remember { mutableStateOf("") }
        var password by remember { mutableStateOf("") }
        var message by remember { mutableStateOf("") }
        var busy by remember { mutableStateOf(false) }
        var signedInName by remember { mutableStateOf("") }
        var signedInRole by remember { mutableStateOf("") }
        var accessToken by remember { mutableStateOf("") }
        val passwordValid = if (registerMode) password.length in 12..128 else password.length in 1..128

        MaterialTheme(colorScheme = lightColorScheme(primary = androidx.compose.ui.graphics.Color(0xFF1455A0))) {
            Surface(Modifier.fillMaxSize(), color = androidx.compose.ui.graphics.Color(0xFFF5F7FA)) {
                Column(Modifier.fillMaxSize().then(if (signedInName.isBlank()) Modifier.verticalScroll(rememberScrollState()) else Modifier).padding(24.dp),
                    horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                    Text("AIDEN", style = MaterialTheme.typography.displaySmall, fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.primary)
                    Text("AIDEN Project – Iraq", style = MaterialTheme.typography.bodyMedium)
                    Spacer(Modifier.height(24.dp))
                    if (signedInName.isNotBlank()) {
                        AidenDashboard(
                            displayName = signedInName,
                            role = signedInRole,
                            accessToken = accessToken,
                            onLogout = {
                                WithdrawalSyncScheduler.cancel(applicationContext)
                                busy = true
                                lifecycleScope.launch {
                                    try {
                                        withContext(Dispatchers.IO) {
                                            vault.withSessionLock {
                                                val token = vault.read()
                                                try { if (!token.isNullOrBlank()) api.logout(token) }
                                                finally { vault.clear() }
                                            }
                                        }
                                    } finally {
                                        signedInName = ""; signedInRole = ""; accessToken = ""; busy = false
                                    }
                                }
                            },
                            logoutEnabled = !busy
                        )
                    } else {
                        Text(if (registerMode) "إنشاء حساب" else "تسجيل الدخول", style = MaterialTheme.typography.headlineSmall)
                        Spacer(Modifier.height(16.dp))
                        if (registerMode) {
                            OutlinedTextField(displayName, { displayName = it }, label = { Text("الاسم الكامل") }, singleLine = true)
                            OutlinedTextField(email, { email = it }, label = { Text("البريد الإلكتروني") }, singleLine = true)
                            OutlinedTextField(username, { username = it }, label = { Text("اسم المستخدم (اختياري)") }, singleLine = true)
                        } else {
                            OutlinedTextField(identifier, { identifier = it }, label = { Text("البريد أو اسم المستخدم") }, singleLine = true)
                        }
                        OutlinedTextField(password, { password = it }, label = { Text("كلمة المرور") },
                            visualTransformation = PasswordVisualTransformation(), singleLine = true)
                        if (registerMode) {
                            Text("كلمة المرور يجب أن تكون من 12 إلى 128 حرفاً.",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Spacer(Modifier.height(12.dp))
                        Button(onClick = {
                            busy = true; message = ""
                            lifecycleScope.launch {
                                try {
                                    if (registerMode) {
                                        val result = withContext(Dispatchers.IO) { api.register(email, username, displayName, password) }
                                        message = result + " يمكنك تسجيل الدخول بعد موافقة الإدارة."
                                        registerMode = false
                                    } else {
                                        val result = withContext(Dispatchers.IO) { api.login(identifier, password) }
                                        if (result.refreshToken.isNotBlank()) {
                                            vault.withSessionLock { vault.save(result.refreshToken) }
                                            WithdrawalSyncScheduler.schedule(this@MainActivity)
                                        } else {
                                            WithdrawalSyncScheduler.cancel(this@MainActivity)
                                            vault.withSessionLock { vault.clear() }
                                        }
                                        signedInName = result.displayName; signedInRole = result.role; accessToken = result.accessToken
                                        password = ""
                                    }
                                } catch (e: Exception) {
                                    message = when (e) {
                                        is ApiFailure -> when (e.status) {
                                            401 -> "بيانات الدخول غير صحيحة."
                                            403 -> "الحساب بانتظار موافقة الإدارة أو غير مفعّل."
                                            409 -> "البريد الإلكتروني أو اسم المستخدم مسجل مسبقاً."
                                            422 -> if (registerMode)
                                                "بيانات التسجيل غير مطابقة للشروط. تحقق من البريد واسم المستخدم وطول كلمة المرور."
                                            else "تحقق من البريد أو اسم المستخدم وكلمة المرور."
                                            else -> e.message ?: "تعذر إكمال الطلب."
                                        }
                                        is ApiConfigurationException -> e.message ?: "عنوان خادم AIDEN غير مضبوط."
                                        else -> e.message?.takeIf { it.isNotBlank() } ?: "تعذر الاتصال بالخادم. تحقق من الإنترنت وحالة الخادم."
                                    }
                                } finally { busy = false }
                            }
                        }, enabled = !busy && passwordValid && if (registerMode) email.isNotBlank() && displayName.isNotBlank() else identifier.isNotBlank(),
                            modifier = Modifier.fillMaxWidth()) {
                            if (busy) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
                            else Text(if (registerMode) "إرسال طلب التسجيل" else "دخول")
                        }
                        TextButton(onClick = { registerMode = !registerMode; message = "" }) {
                            Text(if (registerMode) "لديك حساب؟ تسجيل الدخول" else "إنشاء حساب جديد")
                        }
                        if (!registerMode) {
                            OutlinedButton(
                                onClick = {
                                    // Guest entry is deliberately local: it must never depend on the backend.
                                    WithdrawalSyncScheduler.cancel(this@MainActivity)
                                    vault.withSessionLock { vault.clear() }
                                    signedInName = "زائر"
                                    signedInRole = "guest"
                                    accessToken = ""
                                    message = ""
                                },
                                enabled = !busy,
                                modifier = Modifier.fillMaxWidth()
                            ) { Text(if (busy) "جارٍ الدخول..." else "الدخول كزائر") }
                        }
                        if (message.isNotBlank()) Text(message, color = MaterialTheme.colorScheme.error,
                            style = MaterialTheme.typography.bodyMedium)
                    }
                    Spacer(Modifier.height(24.dp))
                    Text("المعلومات الفنية تُعرض حسب السيارة المحددة ومصادرها المعتمدة.",
                        style = MaterialTheme.typography.bodySmall)
                }
            }
        }
    }
}


@Composable
private fun AidenDashboard(
    displayName: String,
    role: String,
    accessToken: String,
    onLogout: () -> Unit,
    logoutEnabled: Boolean
) {
    var make by remember { mutableStateOf("") }
    var model by remember { mutableStateOf("") }
    var year by remember { mutableStateOf("") }
    var engine by remember { mutableStateOf("") }
    var market by remember { mutableStateOf("") }
    var trim by remember { mutableStateOf("") }
    var vehicleConfirmed by remember { mutableStateOf(false) }
    var offlineVehicle by remember { mutableStateOf(false) }
    var offlineCatalogMode by remember { mutableStateOf(false) }
    var offlineConfigurationId by remember { mutableStateOf<Int?>(null) }
    var selectedModule by remember { mutableStateOf("") }
    var vehicleError by remember { mutableStateOf("") }
    var options by remember { mutableStateOf(iq.aiden.app.auth.VehicleOptions()) }
    var loadingOptions by remember { mutableStateOf(false) }
    var picker by remember { mutableStateOf("") }
    var ecuOptions by remember { mutableStateOf(emptyList<VehicleEcuOption>()) }
    var ecuPickerOpen by remember { mutableStateOf(false) }
    var selectedEcuLabel by remember { mutableStateOf("") }
    var selectedEcuId by remember { mutableStateOf<Int?>(null) }
    var withdrawalSyncMessage by remember { mutableStateOf("جارٍ التحقق من تحديثات المصادر...") }
    val appContext = LocalContext.current.applicationContext
    val withdrawalSyncClient = remember { WithdrawalSyncClient(appContext) }
    val vehicleApi = remember { VehicleApi() }
    val offlineCatalog = remember(appContext) { OfflineVehicleCatalog(appContext) }
    val scope = rememberCoroutineScope()

    // Pass the intended filter values explicitly. Compose state writes are immediate,
    // but values captured by this callback still refer to the previous recomposition.
    // Explicit arguments prevent cascading selectors from querying with stale filters.
    fun reloadOptions(
        makeFilter: String?, modelFilter: String?, yearFilter: String?,
        engineFilter: String?, marketFilter: String?
    ) {
        loadingOptions = true
        vehicleConfirmed = false
        offlineVehicle = false
        offlineConfigurationId = null
        selectedModule = ""
        ecuOptions = emptyList()
        ecuPickerOpen = false
        selectedEcuLabel = ""
        selectedEcuId = null
        scope.launch {
            try {
                val loaded = withContext(Dispatchers.IO) {
                    if (role.equals("guest", ignoreCase = true)) {
                        offlineCatalog.options(makeFilter, modelFilter, yearFilter, engineFilter, marketFilter) to true
                    } else {
                        try {
                            vehicleApi.options(accessToken, makeFilter, modelFilter, yearFilter, engineFilter, marketFilter) to false
                        } catch (networkError: java.io.IOException) {
                            val local = offlineCatalog.options(makeFilter, modelFilter, yearFilter, engineFilter, marketFilter)
                            if (local.makes.isEmpty()) throw networkError
                            local to true
                        }
                    }
                }
                options = loaded.first
                offlineCatalogMode = loaded.second
                if (offlineCatalogMode && !role.equals("guest", ignoreCase = true)) {
                    withdrawalSyncMessage = "الخادم غير متاح؛ تم استخدام قاعدة السيارات المحلية على الجهاز."
                }
                vehicleError = ""
            } catch (e: Exception) {
                vehicleError = e.message ?: "تعذر تحميل خيارات السيارة من قاعدة البيانات"
            } finally {
                loadingOptions = false
            }
        }
    }
    LaunchedEffect(accessToken, role) {
        if (role.equals("guest", ignoreCase = true)) {
            withdrawalSyncMessage = "وضع الزائر: قاعدة السيارات موجودة داخل الجهاز وتعمل دون إنترنت."
            reloadOptions(null, null, null, null, null)
        } else if (accessToken.isNotBlank()) {
            withdrawalSyncMessage = "جارٍ التحقق من تحديثات المصادر..."
            try {
                val sync = withContext(Dispatchers.IO) { withdrawalSyncClient.synchronize(accessToken) }
                withdrawalSyncMessage = if (sync.appliedEvents > 0) {
                    "تم تحديث صلاحية المصادر وإبطال ${sync.appliedEvents} سجل محلي."
                } else {
                    "مصادر البيانات المحلية متزامنة (المؤشر ${sync.cursor})."
                }
            } catch (e: Exception) {
                withdrawalSyncMessage = "تعذر التحقق من سحب المصادر؛ لا تعتمد البيانات المحفوظة دون اتصال حتى نجاح المزامنة."
            }
            reloadOptions(null, null, null, null, null)
        }
    }

    fun resolveSelectedVehicle(ecuId: Int? = null) {
        if (offlineCatalogMode || role.equals("guest", ignoreCase = true)) {
            vehicleError = ""
            loadingOptions = true
            scope.launch {
                try {
                    val local = withContext(Dispatchers.IO) {
                        offlineCatalog.resolve(make, model, year, engine, market, trim.ifBlank { null })
                    }
                    if (local == null) {
                        vehicleConfirmed = false
                        offlineVehicle = false
                        offlineConfigurationId = null
                        vehicleError = "السيارة غير موجودة في قاعدة الجهاز أو أن اختيارها غير محدد بشكل فريد."
                    } else if (local.candidateCount > 1) {
                        vehicleConfirmed = false
                        vehicleError = "توجد أكثر من تهيئة مطابقة محلياً؛ حدد الفئة بدقة."
                    } else {
                        vehicleConfirmed = true
                        offlineVehicle = true
                        offlineConfigurationId = local.configurationId
                        selectedEcuId = null
                        selectedEcuLabel = ""
                        vehicleError = "تم اختيار السيارة من قاعدة الجهاز. حالة التعريف: ${local.reviewState}. السجلات الفنية غير معتمدة ما لم تظهر منشورة."
                    }
                } catch (e: Exception) {
                    vehicleConfirmed = false
                    offlineVehicle = false
                    offlineConfigurationId = null
                    vehicleError = e.message ?: "تعذر فتح قاعدة السيارات المحلية."
                } finally { loadingOptions = false }
            }
            return
        }
        offlineVehicle = false
        offlineConfigurationId = null
        vehicleError = ""
        if (ecuId == null) selectedEcuId = null
        loadingOptions = true
        scope.launch {
            try {
                val result = withContext(Dispatchers.IO) {
                    vehicleApi.resolve(accessToken, make, model, year, engine, market, trim.ifBlank { null }, ecuId)
                }
                when (result.optString("status")) {
                    "resolved" -> {
                        if (ecuId == null && result.optBoolean("requires_ecu_choice")) {
                            selectedEcuId = null
                            ecuOptions = vehicleApi.ecuOptions(result)
                            if (ecuOptions.isNotEmpty()) {
                                ecuPickerOpen = true
                                vehicleConfirmed = false
                                vehicleError = "حدد وحدة التحكم المطابقة قبل فتح البيانات الفنية."
                            } else {
                                vehicleConfirmed = true
                                selectedEcuLabel = ""
                                vehicleError = "تمت مطابقة السيارة مع سجل الخادم."
                            }
                        } else {
                            selectedEcuId = ecuId
                            vehicleConfirmed = true
                            selectedEcuLabel = ecuOptions.firstOrNull { it.ecuId == ecuId }?.displayLabel.orEmpty()
                            ecuPickerOpen = false
                            vehicleError = if (ecuId != null) "تمت مطابقة السيارة ووحدة التحكم المعتمدة."
                                else "تمت مطابقة السيارة مع سجل الخادم."
                        }
                    }
                    "ambiguous" -> {
                        selectedEcuId = null
                        vehicleConfirmed = false
                        vehicleError = "توجد أكثر من مطابقة؛ حدد الفئة بدقة قبل المتابعة."
                    }
                    "ecu_not_found" -> {
                        selectedEcuId = null
                        vehicleConfirmed = false
                        vehicleError = "وحدة التحكم المحددة غير موجودة في قاعدة البيانات."
                    }
                    "ecu_not_approved" -> {
                        selectedEcuId = null
                        vehicleConfirmed = false
                        vehicleError = "وحدة التحكم لم تحصل على اعتماد الإدارة بعد."
                    }
                    "ecu_configuration_mismatch" -> {
                        selectedEcuId = null
                        vehicleConfirmed = false
                        vehicleError = "وحدة التحكم لا تتبع تكوين هذه السيارة."
                    }
                    else -> {
                        selectedEcuId = null
                        vehicleError = "لم يتم العثور على تعريف معتمد مطابق. لا يمكن عرض معلومات فنية لهذه السيارة حالياً."
                    }
                }
            } catch (e: Exception) {
                selectedEcuId = null
                vehicleError = e.message ?: "تعذر التحقق من السيارة"
            } finally { loadingOptions = false }
        }
    }

    val modules = listOf(
        "أكواد الأعطال" to "DTC", "علب الفيوزات والريليات" to "FUSES",
        "الحساسات وطرق الفحص" to "SENSORS", "المخططات الكهربائية" to "WIRING",
        "مساعد AIDEN الذكي" to "AI"
    ).filterNot { role.equals("guest", ignoreCase = true) && it.second == "AI" }
    val choices = when (picker) { "make" -> options.makes; "model" -> options.models; "year" -> options.years; "engine" -> options.engines; "market" -> options.markets; "trim" -> options.trims; else -> emptyList() }

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
            Column { Text("AIDEN", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary); Text("أهلاً $displayName"); Text("الصلاحية: $role", style = MaterialTheme.typography.bodySmall) }
            TextButton(onClick = onLogout, enabled = logoutEnabled) { Text("خروج") }
        }
        Text(withdrawalSyncMessage, style = MaterialTheme.typography.bodySmall,
            color = if (withdrawalSyncMessage.startsWith("تعذر")) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.secondary)
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("حدد السيارة من قاعدة البيانات", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
                Text(if (role.equals("guest", ignoreCase = true)) "الخيارات تُحمّل من قاعدة SQLite داخل الجهاز، ولا تحتاج اتصالاً." else "الخيارات تُحمّل من قاعدة البيانات؛ لا تُقبل الكتابة الحرة كبديل عن تعريف المركبة.", style = MaterialTheme.typography.bodySmall)
                if (role.equals("guest", ignoreCase = true) && !loadingOptions && options.makes.isEmpty()) {
                    Text(
                        "قاعدة السيارات موجودة محلياً، لكن لا توجد حالياً مركبات معتمدة للعرض. السجلات قيد المراجعة مخفية حفاظاً على دقة المعلومات.",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.secondary
                    )
                }
                @Composable fun pick(label: String, key: String, value: String, enabled: Boolean) {
                    OutlinedButton(onClick = { picker = key }, enabled = enabled, modifier = Modifier.fillMaxWidth()) { Text("$label: ${value.ifBlank { "اختر" }}") }
                }
                pick("الشركة", "make", make, !loadingOptions && options.makes.isNotEmpty())
                pick("الموديل", "model", model, make.isNotBlank() && options.models.isNotEmpty())
                pick("السنة", "year", year, model.isNotBlank() && options.years.isNotEmpty())
                pick("رمز المحرك", "engine", engine, year.isNotBlank() && options.engines.isNotEmpty())
                pick("السوق", "market", market, engine.isNotBlank() && options.markets.isNotEmpty())
                if (options.trims.size > 1) pick("الفئة", "trim", trim, market.isNotBlank())
                if (loadingOptions) CircularProgressIndicator(Modifier.size(22.dp))
                Button(onClick = {
                    vehicleError = ""; vehicleConfirmed = false
                    if (listOf(make, model, year, engine, market).any { it.isBlank() } || (options.trims.size > 1 && trim.isBlank())) { vehicleError = "أكمل بيانات السيارة وحدد الفئة عند وجود أكثر من خيار." }
                    else {
                        selectedModule = ""
                        ecuOptions = emptyList()
                        selectedEcuLabel = ""
                        selectedEcuId = null
                        resolveSelectedVehicle()
                    }
                }, enabled = !loadingOptions && make.isNotBlank() && model.isNotBlank() && year.isNotBlank() && engine.isNotBlank() && market.isNotBlank() && (options.trims.size <= 1 || trim.isNotBlank()), modifier = Modifier.fillMaxWidth()) { Text("مطابقة السيارة مع قاعدة البيانات") }
                if (vehicleError.isNotBlank()) Text(vehicleError, color = if (vehicleConfirmed) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.error)
                if (vehicleConfirmed) Text((if (offlineVehicle) "اختيار محلي (ليس اعتماداً فنياً): " else "مطابقة معتمدة: ") + "$make $model $year — $engine — $market ${trim}" +
                    if (selectedEcuLabel.isNotBlank()) "\nECU: $selectedEcuLabel" else "", color = MaterialTheme.colorScheme.primary)
                if (ecuPickerOpen) AlertDialog(
                    onDismissRequest = { ecuPickerOpen = false },
                    title = { Text("اختر وحدة التحكم ECU") },
                    text = {
                        Column(Modifier.heightIn(max = 320.dp).verticalScroll(rememberScrollState())) {
                            ecuOptions.forEach { ecu ->
                                TextButton(onClick = { resolveSelectedVehicle(ecu.ecuId) },
                                    enabled = !loadingOptions, modifier = Modifier.fillMaxWidth()) {
                                    Text(ecu.displayLabel.ifBlank { "ECU #${ecu.ecuId}" })
                                }
                            }
                        }
                    },
                    confirmButton = { TextButton(onClick = { ecuPickerOpen = false }) { Text("إلغاء") } }
                )
                if (picker.isNotBlank()) AlertDialog(onDismissRequest = { picker = "" }, title = { Text("اختر ${when(picker) { "make" -> "الشركة"; "model" -> "الموديل"; "year" -> "السنة"; "engine" -> "المحرك"; "market" -> "السوق"; else -> "الفئة" }}") }, text = {
                    Column(Modifier.heightIn(max = 320.dp).verticalScroll(rememberScrollState())) { choices.forEach { option -> TextButton(onClick = {
                        val nextMake = if (picker == "make") option else make
                        val nextModel = when (picker) { "make" -> ""; "model" -> option; else -> model }
                        val nextYear = when (picker) { "make", "model" -> ""; "year" -> option; else -> year }
                        val nextEngine = when (picker) { "make", "model", "year" -> ""; "engine" -> option; else -> engine }
                        val nextMarket = when (picker) { "make", "model", "year", "engine" -> ""; "market" -> option; else -> market }
                        val nextTrim = when (picker) { "make", "model", "year", "engine", "market" -> ""; "trim" -> option; else -> trim }
                        make = nextMake; model = nextModel; year = nextYear
                        engine = nextEngine; market = nextMarket; trim = nextTrim
                        picker = ""
                        reloadOptions(nextMake.ifBlank { null }, nextModel.ifBlank { null }, nextYear.ifBlank { null },
                            nextEngine.ifBlank { null }, nextMarket.ifBlank { null })
                    }, modifier = Modifier.fillMaxWidth()) { Text(option) } } }
                }, confirmButton = { TextButton(onClick = { picker = "" }) { Text("إغلاق") } })
            }
        }
        Text("أقسام الصيانة والتشخيص", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
        modules.forEach { (label, key) -> Card(onClick = { selectedModule = if (vehicleConfirmed) key else "VEHICLE_REQUIRED" }, modifier = Modifier.fillMaxWidth()) { Row(Modifier.fillMaxWidth().padding(16.dp), horizontalArrangement = Arrangement.SpaceBetween) { Text(label); Text("فتح", color = MaterialTheme.colorScheme.primary) } } }
        if (role.equals("admin", ignoreCase = true)) {
            Card(onClick = { selectedModule = "ADMIN_REVIEW" }, modifier = Modifier.fillMaxWidth()) { Row(Modifier.fillMaxWidth().padding(16.dp), horizontalArrangement = Arrangement.SpaceBetween) { Text("مراجعة واعتماد المعلومات الفنية", fontWeight = FontWeight.SemiBold); Text("إدارة", color = MaterialTheme.colorScheme.primary) } }
        }
        if (role.equals("technician", ignoreCase = true) || role.equals("admin", ignoreCase = true)) {
            Card(onClick = { selectedModule = if (vehicleConfirmed) "REPAIR_CASES" else "VEHICLE_REQUIRED" }, modifier = Modifier.fillMaxWidth()) {
                Row(Modifier.fillMaxWidth().padding(16.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text("سجل حالات الإصلاح", fontWeight = FontWeight.SemiBold)
                    Text("فتح الحالة", color = MaterialTheme.colorScheme.primary)
                }
            }
            Card(onClick = { selectedModule = "CORRECTION_SUBMIT" }, modifier = Modifier.fillMaxWidth()) {
                Row(Modifier.fillMaxWidth().padding(16.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text("اقتراح تصحيح معلومة فنية", fontWeight = FontWeight.SemiBold)
                    Text("إرسال للمراجعة", color = MaterialTheme.colorScheme.primary)
                }
            }
        }
        when (selectedModule) {
            "VEHICLE_REQUIRED" -> Text("يجب مطابقة السيارة مع قاعدة البيانات قبل فتح المعلومات الفنية.", color = MaterialTheme.colorScheme.error)
            "ADMIN_REVIEW" -> if (role.equals("admin", ignoreCase = true)) AdminCorrectionReview(accessToken) else Text("هذه الشاشة للمسؤول فقط.", color = MaterialTheme.colorScheme.error)
            "CORRECTION_SUBMIT" -> if (role.equals("technician", ignoreCase = true) || role.equals("admin", ignoreCase = true)) CorrectionSubmissionScreen(accessToken) else Text("هذه الشاشة للفنيين والمسؤولين فقط.", color = MaterialTheme.colorScheme.error)
            "FUSES" -> if (offlineVehicle && offlineConfigurationId != null) OfflineCatalogDetailScreen(offlineCatalog, offlineConfigurationId!!, "FUSES") else FuseRelayLookupScreen(accessToken, make, model, year, engine, market, trim)
            "DTC" -> if (offlineVehicle && offlineConfigurationId != null) OfflineCatalogDetailScreen(offlineCatalog, offlineConfigurationId!!, "DTC") else DtcLookupScreen(accessToken, make, model, year, engine, market, trim, selectedEcuId)
            "SENSORS" -> if (offlineVehicle && offlineConfigurationId != null) OfflineCatalogDetailScreen(offlineCatalog, offlineConfigurationId!!, "SENSORS") else ComponentLookupScreen(accessToken, make, model, year, engine, market, trim, selectedEcuId)
            "WIRING" -> if (offlineVehicle && offlineConfigurationId != null) OfflineCatalogDetailScreen(offlineCatalog, offlineConfigurationId!!, "WIRING") else WiringLookupScreen(accessToken, make, model, year, engine, market, trim, selectedEcuId)
            "REPAIR_CASES" -> if (role.equals("technician", ignoreCase = true) || role.equals("admin", ignoreCase = true)) RepairCaseScreen(accessToken, make, model, year, engine, market, trim.ifBlank { null }) else Text("هذه الشاشة للفنيين والمسؤولين فقط.", color = MaterialTheme.colorScheme.error)
            "" -> Text("اختر قسماً بعد مطابقة السيارة.", style = MaterialTheme.typography.bodySmall)
            else -> Card(Modifier.fillMaxWidth()) { Column(Modifier.padding(14.dp)) { Text("القسم: ${modules.firstOrNull { it.second == selectedModule }?.first ?: selectedModule}", fontWeight = FontWeight.SemiBold); Text("هذا القسم سيُفعّل بعد ربط بياناته الفنية المنشورة والمعتمدة.", style = MaterialTheme.typography.bodySmall) } }
        }
        Text("AIDEN Project – Iraq | المعلومات الفنية مرتبطة بمصدر ونطاق انطباق.", style = MaterialTheme.typography.labelSmall)
    }
}


@Composable
private fun OfflineModuleNotice(title: String, approvedCount: Int, itemLabel: String) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(title, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
            Text("هذه الشاشة تقرأ من قاعدة البيانات الموجودة داخل الجهاز.")
            Text("عدد السجلات $itemLabel المتاحة لهذه السيارة: $approvedCount")
            if (approvedCount == 0) {
                Text("لا توجد حالياً سجلات منشورة ومعتمدة لهذا القسم في النسخة المحلية.", color = MaterialTheme.colorScheme.error)
                Text("السجلات قيد المراجعة لا تُعرض كتعليمات إصلاح أو قيم فنية.")
            } else {
                Text("توجد سجلات منشورة ومعتمدة، لكن واجهة عرض تفاصيلها المحلية ما زالت قيد الربط.")
            }
        }
    }
}


@Composable
private fun OfflineCatalogDetailScreen(
    catalog: OfflineVehicleCatalog,
    configurationId: Int,
    section: String
) {
    var records by remember(catalog, configurationId, section) {
        mutableStateOf<List<iq.aiden.app.auth.OfflineCatalogEntry>>(emptyList())
    }
    var loading by remember(catalog, configurationId, section) { mutableStateOf(true) }
    var error by remember(catalog, configurationId, section) { mutableStateOf("") }

    val heading = when (section) {
        "DTC" -> "أكواد الأعطال وإجراءات التشخيص"
        "FUSES" -> "الفيوزات والريليات"
        "SENSORS" -> "الحساسات والمكوّنات وطرق الفحص"
        "WIRING" -> "المخططات والفيش وأطراف التوصيل"
        else -> "بيانات فنية محلية"
    }

    LaunchedEffect(catalog, configurationId, section) {
        loading = true
        error = ""
        try {
            records = withContext(Dispatchers.IO) {
                catalog.details(configurationId, section)
            }
        } catch (e: Exception) {
            error = e.message ?: "تعذر قراءة قاعدة البيانات المحلية"
            records = emptyList()
        } finally {
            loading = false
        }
    }

    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(heading, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text("المعلومات تُقرأ من SQLite داخل الجهاز، ولا تحتاج اتصالاً بالخادم.")
        if (loading) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
                Spacer(Modifier.width(10.dp))
                Text("جاري قراءة البيانات المحلية…")
            }
        }
        if (error.isNotBlank()) Text(error, color = MaterialTheme.colorScheme.error)
        if (!loading && error.isBlank() && records.isEmpty()) {
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("لا توجد حالياً تفاصيل منشورة ومعتمدة لهذا القسم.", fontWeight = FontWeight.SemiBold)
                    Text("تُعرض فقط السجلات المرتبطة بمصدر فعّال ودليل انطباق معتمد. السجلات قيد المراجعة لا تظهر كتعليمات إصلاح.")
                }
            }
        }
        records.forEach { record ->
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(record.title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    if (record.subtitle.isNotBlank()) {
                        Text(record.subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.primary)
                    }
                    if (record.details.isNotBlank()) Text(record.details)
                    if (record.sourceTitle.isNotBlank()) {
                        Divider()
                        Text("المصدر: " + record.sourceTitle, style = MaterialTheme.typography.labelSmall)
                    }
                    if (record.sourceUrl.isNotBlank()) {
                        Text(record.sourceUrl, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.tertiary)
                    }
                }
            }
        }
    }
}

@Composable
private fun ComponentLookupScreen(token: String, make: String, model: String, year: String, engine: String, market: String, trim: String, ecuId: Int?) {
    val appContext = LocalContext.current
    val api = remember(appContext) { iq.aiden.app.auth.ComponentApi(appContext) }
    val scope= rememberCoroutineScope()
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var result by remember { mutableStateOf<iq.aiden.app.auth.ComponentLookupResult?>(null) }
    Column(Modifier.fillMaxWidth(), verticalArrangement=Arrangement.spacedBy(10.dp)) {
        Text("الحساسات ومواقعها وطرق الفحص", style=MaterialTheme.typography.titleLarge, fontWeight=FontWeight.Bold)
        Text("السيارة: $make $model $year — $engine — $market $trim", style=MaterialTheme.typography.bodySmall)
        Text("تُعرض فقط بيانات الحساسات والفحوص المنشورة والمعتمدة لهذه التهيئة.", style=MaterialTheme.typography.bodySmall)
        Button(onClick={
            loading=true; error=""; result=null
            scope.launch { try { result=withContext(Dispatchers.IO){api.lookup(token,make,model,year,engine,market,trim.ifBlank{null},ecuId)} }
                catch(e:Exception){error=e.message ?: "تعذر تحميل بيانات الحساسات"} finally{loading=false} }
        }, enabled=!loading, modifier=Modifier.fillMaxWidth()) {
            if(loading) CircularProgressIndicator(Modifier.size(18.dp),strokeWidth=2.dp) else Text("تحميل بيانات الحساسات")
        }
        if(error.isNotBlank()) Text(error,color=MaterialTheme.colorScheme.error)
        result?.let { data ->
            if (data.offline) Text("بيانات الحساسات محفوظة محلياً من آخر استجابة معتمدة؛ تحقق من المصدر قبل تنفيذ أي فحص.",
                color = MaterialTheme.colorScheme.tertiary, style = MaterialTheme.typography.bodySmall)
            when(data.status) {
                "matched" -> if(data.records.isEmpty()) Text("لا توجد سجلات معتمدة لهذه السيارة حالياً.")
                "ecu_required" -> Text("يلزم تحديد وحدة ECU المطابقة قبل عرض هذه البيانات.",color=MaterialTheme.colorScheme.error)
                "no_approved_component_data" -> Text("لا توجد معلومات حساسات منشورة ومعتمدة لهذه التهيئة. هذا لا يعني عدم وجود الحساسات.")
                else -> Text("تعذر تثبيت تعريف السيارة بشكل فريد.",color=MaterialTheme.colorScheme.error)
            }
            data.records.forEach { item ->
                Card(Modifier.fillMaxWidth()) { Column(Modifier.padding(14.dp),verticalArrangement=Arrangement.spacedBy(6.dp)) {
                    Text(item.name,style=MaterialTheme.typography.titleMedium,fontWeight=FontWeight.Bold)
                    Text("النوع: ${item.type} | الثقة: ${item.confidence}")
                    Text("الموقع: ${item.location}")
                    if(item.access.isNotBlank()) Text("ملاحظة الوصول: ${item.access}")
                    if(item.note.isNotBlank()) Text(item.note)
                    if(item.ecuId.isNotBlank()) Text("ECU ID: ${item.ecuId}")
                    Divider()
                    Text("مصدر الموقع: ${item.sourceTitle} — ${item.publisher}",style=MaterialTheme.typography.bodySmall)
                    if(item.sourceUrl.isNotBlank()) Text(item.sourceUrl,style=MaterialTheme.typography.labelSmall,color=MaterialTheme.colorScheme.primary)
                    if(item.tests.isEmpty()) Text("لا توجد خطوات فحص منشورة ومعتمدة لهذا الحساس بعد.",style=MaterialTheme.typography.bodySmall)
                    item.tests.forEach { test ->
                        Divider(); Text(test.name,fontWeight=FontWeight.SemiBold)
                        if(test.tools.isNotBlank()) Text("الأدوات: ${test.tools}")
                        if(test.conditions.isNotBlank()) Text("الشروط: ${test.conditions}")
                        Text(test.procedure)
                        if(test.expected.isNotBlank()) Text("القيمة المنشورة: ${test.expected} ${test.unit}")
                        if(test.criteria.isNotBlank()) Text("معيار النجاح/الفشل: ${test.criteria}")
                        if(test.safety.isNotBlank()) Text("تنبيه السلامة: ${test.safety}",color=MaterialTheme.colorScheme.error)
                        Text("ثقة الفحص: ${test.confidence} | المصدر: ${test.sourceTitle} — ${test.publisher}",style=MaterialTheme.typography.labelSmall)
                        if(test.sourceUrl.isNotBlank()) Text(test.sourceUrl,style=MaterialTheme.typography.labelSmall,color=MaterialTheme.colorScheme.primary)
                    }
                } }
            }
            if(data.note.isNotBlank()) Text(data.note,style=MaterialTheme.typography.bodySmall)
            if(data.safety.isNotBlank()) Text(data.safety,color=MaterialTheme.colorScheme.error,style=MaterialTheme.typography.bodySmall)
        }
    }
}


@Composable
private fun FuseRelayLookupScreen(token: String, make: String, model: String, year: String, engine: String, market: String, trim: String) {
    val appContext = LocalContext.current
    val fuseApi = remember(appContext) { iq.aiden.app.auth.FuseApi(appContext) }
    val relayApi = remember(appContext) { iq.aiden.app.auth.RelayApi(appContext) }
    val scope = rememberCoroutineScope()
    var tab by remember { mutableStateOf("fuses") }
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var searchQuery by remember { mutableStateOf("") }
    var fuseResult by remember { mutableStateOf<iq.aiden.app.auth.FuseLookupResult?>(null) }
    var relayResult by remember { mutableStateOf<iq.aiden.app.auth.RelayLookupResult?>(null) }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("الفيوزات والريليات", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text("السيارة: $make $model $year — $engine — $market $trim", style = MaterialTheme.typography.bodySmall)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(selected = tab == "fuses", onClick = { tab = "fuses"; error = "" }, label = { Text("الفيوزات") })
            FilterChip(selected = tab == "relays", onClick = { tab = "relays"; error = "" }, label = { Text("الريليات") })
        }
        Text("تُعرض السجلات المنشورة والمعتمدة لهذه التهيئة فقط. لا تعتمد على الرقم أو الأمبير قبل مطابقة المصدر والمخطط.", style = MaterialTheme.typography.bodySmall)
        OutlinedTextField(
            value = searchQuery, onValueChange = { searchQuery = it },
            label = { Text(if (tab == "fuses") "ابحث برقم الفيوز أو الوظيفة أو العلبة" else "ابحث برقم الريليه أو الوظيفة أو الموضع") },
            singleLine = true, modifier = Modifier.fillMaxWidth()
        )
        Button(onClick = {
            loading = true; error = ""
            scope.launch { try {
                if (tab == "fuses") fuseResult = withContext(Dispatchers.IO) { fuseApi.lookup(token, make, model, year, engine, market, trim.ifBlank { null }) }
                else relayResult = withContext(Dispatchers.IO) { relayApi.lookup(token, make, model, year, engine, market, trim.ifBlank { null }) }
            } catch (e: Exception) { error = e.message ?: "تعذر تحميل البيانات" } finally { loading = false } }
        }, enabled = !loading, modifier = Modifier.fillMaxWidth()) {
            if (loading) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
            else Text(if (tab == "fuses") "تحميل الفيوزات المعتمدة" else "تحميل الريليات المعتمدة")
        }
        if (error.isNotBlank()) Text(error, color = MaterialTheme.colorScheme.error)
        if (tab == "fuses") fuseResult?.let { data ->
            if (data.offline) Text("بيانات محفوظة محلياً — آخر تحديث من الخادم قديم، طابق المصدر قبل العمل.", color = MaterialTheme.colorScheme.tertiary, style = MaterialTheme.typography.bodySmall)
            when (data.status) {
                "matched" -> if (data.fuses.isEmpty()) Text("لا توجد فيوزات معتمدة لهذه السيارة حالياً.")
                "vehicle_not_uniquely_resolved" -> Text("تعذر تحديد السيارة بشكل فريد.", color = MaterialTheme.colorScheme.error)
                else -> Text("لا توجد بيانات فيوزات منشورة ومعتمدة لهذه التهيئة.")
            }
            val q = searchQuery.trim()
            val filteredFuses = data.fuses.filter { f -> q.isBlank() || listOf(f.fuseNumber, f.amperage, f.function, f.boxName, f.locationType, f.physicalNote).any { it.contains(q, ignoreCase = true) } }
            if (filteredFuses.isEmpty() && data.fuses.isNotEmpty()) Text("ماكو نتائج تطابق البحث.")
            if (q.isBlank() && data.fuses.isNotEmpty()) {
                Text("دليل علب الفيوزات", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                Text("ملخص العلب ومواقعها حسب السجلات المعتمدة. الصور غير متاحة ما لم يرفقها مصدر موثق.", style = MaterialTheme.typography.bodySmall)
                data.fuses.groupBy { it.boxName to it.locationType }.toSortedMap(compareBy<Pair<String, String>> { it.first }.thenBy { it.second }).forEach { (box, records) ->
                    Card(Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text(box.first.ifBlank { "علبة فيوز غير مسماة" }, fontWeight = FontWeight.Bold)
                            Text("نوع/موقع العلبة: ${box.second.ifBlank { "غير محدد بالمصدر" }}")
                            Text("عدد الفيوزات الموثقة: ${records.size}")
                            val notes = records.map { it.physicalNote.trim() }.filter { it.isNotBlank() }.distinct()
                            if (notes.isNotEmpty()) notes.forEach { Text("وصف الموقع: $it", style = MaterialTheme.typography.bodySmall) }
                            else Text("وصف الموقع التفصيلي غير متوفر في البيانات المعتمدة.", style = MaterialTheme.typography.bodySmall)
                        }
                    }
                }
            }
            filteredFuses.forEach { f -> Card(Modifier.fillMaxWidth()) { Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("${f.boxName} — ${f.locationType}", fontWeight = FontWeight.Bold)
                Text("الفيوز: ${f.fuseNumber} | الأمبير: ${f.amperage.ifBlank { "غير موثق" }}")
                Text("الوظيفة: ${f.function.ifBlank { "غير موثقة" }}")
                if (f.physicalNote.isNotBlank()) Text("الموقع: ${f.physicalNote}", style = MaterialTheme.typography.bodySmall)
                Text("المصدر: ${f.sourceTitle} — ${f.publisher}", style = MaterialTheme.typography.labelSmall)
                if (f.sourceUrl.isNotBlank()) Text(f.sourceUrl, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                Text("مستوى الثقة: ${f.confidence}", style = MaterialTheme.typography.labelSmall)
            } } }
            if (data.note.isNotBlank()) Text(data.note, style = MaterialTheme.typography.bodySmall)
        }
        else relayResult?.let { data ->
            if (data.offline) Text("بيانات محفوظة محلياً — آخر تحديث من الخادم قديم، طابق المصدر قبل العمل.", color = MaterialTheme.colorScheme.tertiary, style = MaterialTheme.typography.bodySmall)
            when (data.status) {
                "matched" -> if (data.relays.isEmpty()) Text("لا توجد ريليات معتمدة لهذه السيارة حالياً.")
                "vehicle_not_uniquely_resolved" -> Text("تعذر تحديد السيارة بشكل فريد.", color = MaterialTheme.colorScheme.error)
                else -> Text("لا توجد بيانات ريليات منشورة ومعتمدة لهذه التهيئة.")
            }
            val q = searchQuery.trim()
            val filteredRelays = data.relays.filter { r -> q.isBlank() || listOf(r.position, r.relayNumber, r.function, r.boxName, r.locationType, r.physicalNote).any { it.contains(q, ignoreCase = true) } }
            if (filteredRelays.isEmpty() && data.relays.isNotEmpty()) Text("ماكو نتائج تطابق البحث.")
            filteredRelays.forEach { r -> Card(Modifier.fillMaxWidth()) { Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("${r.boxName} — ${r.locationType}", fontWeight = FontWeight.Bold)
                Text("الموضع: ${r.position} | رقم الريليه: ${r.relayNumber}")
                Text("الوظيفة: ${r.function}")
                if (r.physicalNote.isNotBlank()) Text("الموقع: ${r.physicalNote}", style = MaterialTheme.typography.bodySmall)
                Text("المصدر: ${r.sourceTitle} — ${r.publisher}", style = MaterialTheme.typography.labelSmall)
                if (r.sourceUrl.isNotBlank()) Text(r.sourceUrl, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
            } } }
            if (data.note.isNotBlank()) Text(data.note, style = MaterialTheme.typography.bodySmall)
        }
    }
}


@Composable
private fun WiringLookupScreen(token: String, make: String, model: String, year: String, engine: String, market: String, trim: String, ecuId: Int?) {
    val appContext = LocalContext.current
    val api = remember(appContext) { iq.aiden.app.auth.WiringApi(appContext) }
    val scope = rememberCoroutineScope()
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var result by remember { mutableStateOf<iq.aiden.app.auth.WiringLookupResult?>(null) }
    var pinQuery by remember { mutableStateOf("") }
    var selectedEcuId by remember(ecuId) { mutableStateOf(ecuId?.toString().orEmpty()) }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("المخططات الكهربائية وأطراف الفيش", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text("السيارة: $make $model $year — $engine — $market $trim", style = MaterialTheme.typography.bodySmall)
        Text("تظهر المخططات وأرقام الأطراف المنشورة والمعتمدة لهذه التهيئة فقط.", style = MaterialTheme.typography.bodySmall)
        Button(onClick = {
            loading = true; error = ""; result = null
            scope.launch { try {
                result = withContext(Dispatchers.IO) { api.lookup(token, make, model, year, engine, market, trim.ifBlank { null }, selectedEcuId.toIntOrNull()) }
            } catch (e: Exception) { error = e.message ?: "تعذر تحميل المخططات" } finally { loading = false } }
        }, enabled = !loading, modifier = Modifier.fillMaxWidth()) {
            if (loading) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp) else Text("تحميل المخططات المعتمدة")
        }
        if (error.isNotBlank()) Text(error, color = MaterialTheme.colorScheme.error)
        result?.let { data ->
            if (data.offline) Text("المخططات محفوظة محلياً من آخر استجابة معتمدة؛ طابق رقم المستند والفيشة قبل العمل.",
                color = MaterialTheme.colorScheme.tertiary, style = MaterialTheme.typography.bodySmall)
            val allPins = data.diagrams.sumOf { it.pins.size }
            val normalizedQuery = pinQuery.trim().lowercase()
            val visibleDiagrams = data.diagrams.map { diagram ->
                diagram to diagram.pins.filter { pin ->
                    normalizedQuery.isBlank() || listOf(pin.connector, pin.pin, pin.function, pin.color, pin.circuit)
                        .any { it.lowercase().contains(normalizedQuery) }
                }
            }.filter { (diagram, pins) -> normalizedQuery.isBlank() || pins.isNotEmpty() ||
                listOf(diagram.system, diagram.title).any { it.lowercase().contains(normalizedQuery) } }
            Text("المخططات: ${data.diagrams.size} | أطراف الفيش المنشورة: $allPins", style = MaterialTheme.typography.bodySmall)
            OutlinedTextField(pinQuery, { pinQuery = it }, label = { Text("بحث داخل الفيش والأطراف والوظائف") },
                singleLine = true, modifier = Modifier.fillMaxWidth())
            when (data.status) {
                "matched" -> if (data.diagrams.isEmpty()) Text("لا توجد مخططات معتمدة لهذه السيارة حالياً.")
                "ecu_required" -> {
                    Text("حدد وحدة ECU المطابقة قبل عرض المخططات.", color = MaterialTheme.colorScheme.error)
                    data.ecuOptions.forEach { ecu ->
                        Text("${ecu.id} — ${ecu.system}: ${ecu.module} ${ecu.manufacturer} ${ecu.partNumber}".trim(),
                            style = MaterialTheme.typography.bodySmall)
                    }
                    OutlinedTextField(selectedEcuId, { selectedEcuId = it.filter(Char::isDigit) },
                        label = { Text("رقم ECU من القائمة") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    Button(onClick = {
                        loading = true; error = ""; result = null
                        scope.launch { try {
                            result = withContext(Dispatchers.IO) { api.lookup(token, make, model, year, engine, market, trim.ifBlank { null }, selectedEcuId.toIntOrNull()) }
                        } catch (e: Exception) { error = e.message ?: "تعذر تحميل المخططات" } finally { loading = false } }
                    }, enabled = !loading && selectedEcuId.toIntOrNull() != null, modifier = Modifier.fillMaxWidth()) {
                        Text("تحميل مخططات ECU المحدد")
                    }
                }
                "no_approved_wiring_data" -> Text("لا توجد مخططات منشورة ومعتمدة لهذه التهيئة حالياً.")
                else -> Text("تعذر تثبيت تعريف السيارة بشكل فريد.", color = MaterialTheme.colorScheme.error)
            }
            visibleDiagrams.forEach { (diagram, filteredPins) ->
                Card(Modifier.fillMaxWidth()) { Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(diagram.title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    Text("النظام: ${diagram.system} | الثقة: ${diagram.confidence}")
                    if (diagram.page.isNotBlank()) Text("صفحة المستند: ${diagram.page}")
                    if (diagram.revision.isNotBlank()) Text("الإصدار: ${diagram.revision}")
                    if (diagram.ecuId.isNotBlank()) Text("ECU ID: ${diagram.ecuId}")
                    Text("المصدر: ${diagram.sourceTitle} — ${diagram.publisher}", style = MaterialTheme.typography.bodySmall)
                    val diagramProvenance = listOfNotNull(diagram.sourceDocumentNumber.takeIf { it.isNotBlank() }?.let { "رقم المستند: $it" },
                        diagram.sourceDocumentRevision.takeIf { it.isNotBlank() }?.let { "مراجعة المصدر: $it" },
                        diagram.sourcePublicationDate.takeIf { it.isNotBlank() }?.let { "تاريخ النشر: $it" }).joinToString(" | ")
                    if (diagramProvenance.isNotBlank()) Text(diagramProvenance, style = MaterialTheme.typography.labelSmall)
                    if (diagram.sourceUrl.isNotBlank()) Text(diagram.sourceUrl, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                    if (diagram.assetRef.isNotBlank()) Text("مرجع ملف المخطط: ${diagram.assetRef}", style = MaterialTheme.typography.bodySmall)
                    Divider()
                    Text("أطراف الفيش المنشورة", fontWeight = FontWeight.SemiBold)
                    if (diagram.pins.isEmpty()) Text("لا توجد تعيينات أطراف منشورة لهذا المخطط بعد.", style = MaterialTheme.typography.bodySmall)
                    else if (filteredPins.isEmpty()) Text("لا توجد أطراف تطابق عبارة البحث ضمن هذا المخطط.", style = MaterialTheme.typography.bodySmall)
                    filteredPins.forEach { pin ->
                        Text("${pin.connector} — الطرف ${pin.pin}: ${pin.function}", fontWeight = FontWeight.Medium)
                        val details = listOfNotNull(pin.color.takeIf { it.isNotBlank() }?.let { "لون السلك: $it" },
                            pin.gauge.takeIf { it.isNotBlank() }?.let { "القياس: $it" },
                            pin.circuit.takeIf { it.isNotBlank() }?.let { "الدائرة: $it" }).joinToString(" | ")
                        if (details.isNotBlank()) Text(details, style = MaterialTheme.typography.bodySmall)
                        Text("الثقة: ${pin.confidence} | ${pin.sourceTitle} — ${pin.publisher}", style = MaterialTheme.typography.labelSmall)
                        val pinProvenance = listOfNotNull(pin.sourceDocumentNumber.takeIf { it.isNotBlank() }?.let { "رقم المستند: $it" },
                            pin.sourceDocumentRevision.takeIf { it.isNotBlank() }?.let { "مراجعة المصدر: $it" },
                            pin.sourcePublicationDate.takeIf { it.isNotBlank() }?.let { "تاريخ النشر: $it" }).joinToString(" | ")
                        if (pinProvenance.isNotBlank()) Text(pinProvenance, style = MaterialTheme.typography.labelSmall)
                        if (pin.sourceUrl.isNotBlank()) Text(pin.sourceUrl, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                        Divider()
                    }
                } }
            }
            if (normalizedQuery.isNotBlank() && visibleDiagrams.isEmpty()) Text("لم نعثر على تطابق ضمن المخططات المعتمدة.", style = MaterialTheme.typography.bodySmall)
            if (data.note.isNotBlank()) Text(data.note, style = MaterialTheme.typography.bodySmall)
            if (data.safety.isNotBlank()) Text(data.safety, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
        }
    }
}


@Composable
private fun DtcLookupScreen(
    token: String, make: String, model: String, year: String,
    engine: String, market: String, trim: String, ecuId: Int?
) {
    val appContext = androidx.compose.ui.platform.LocalContext.current
    val api = remember(appContext) { DtcApi(appContext) }
    val scope = rememberCoroutineScope()
    var code by remember { mutableStateOf("") }
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var status by remember { mutableStateOf("") }
    var records by remember { mutableStateOf<List<DtcRecord>>(emptyList()) }
    var disclaimer by remember { mutableStateOf("تفسير الكود لا يثبت وحده تلف أي قطعة.") }

    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("تشخيص أكواد الأعطال DTC", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text("السيارة: $make $model $year — $engine — $market ${trim}", style = MaterialTheme.typography.bodySmall)
        Text("أدخل الكود كما ظهر بجهاز الفحص، مثال: P0101 أو U0100.", style = MaterialTheme.typography.bodySmall)
        OutlinedTextField(
            value = code,
            onValueChange = { value -> code = value.filter { it.isLetterOrDigit() }.uppercase().take(16) },
            label = { Text("رمز العطل DTC") }, singleLine = true,
            modifier = Modifier.fillMaxWidth()
        )
        Button(onClick = {
            val normalized = code.trim().uppercase()
            if (!normalized.matches(Regex("[PBCU][0-9A-F]{4}"))) {
                error = "صيغة الكود غير صحيحة. أدخل كوداً مثل P0101 أو U0100."
                records = emptyList(); status = ""
            } else {
                loading = true; error = ""; status = ""; records = emptyList()
                scope.launch {
                    try {
                        val result = withContext(Dispatchers.IO) {
                            api.lookup(token, make, model, year, engine, market, trim.ifBlank { null }, normalized, ecuId)
                        }
                        status = result.status; records = result.records; disclaimer = result.disclaimer
                        if (result.offline) error = "وضع عدم الاتصال: هذه نتيجة محفوظة سابقاً لنفس السيارة والكود، وليست تحديثاً مباشراً."
                    } catch (e: Exception) {
                        error = e.message ?: "تعذر الاتصال بخدمة أكواد الأعطال"
                    } finally { loading = false }
                }
            }
        }, enabled = !loading && code.length >= 5, modifier = Modifier.fillMaxWidth()) {
            if (loading) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp) else Text("بحث عن الكود")
        }
        if (error.isNotBlank()) Text(error, color = MaterialTheme.colorScheme.error)
        when (status) {
            "matched" -> if (records.isNotEmpty()) {
                Text("نتائج مطابقة ومعتمدة لهذه السيارة", color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.SemiBold)
                records.forEach { record -> DtcResultCard(record) }
            }
            "ecu_required" -> Text("هذا الكود مرتبط بوحدة تحكم محددة. يلزم تحديد ECU الصحيح قبل عرض تفسيره.", color = MaterialTheme.colorScheme.error)
            "no_approved_vehicle_fitment" -> Text("الكود غير متوفر حالياً ببيانات منشورة ومعتمدة لهذه التهيئة. لا يعني ذلك أن الكود غير موجود؛ قد تكون بياناته قيد المراجعة أو غير مطابقة للسوق والمحرك.")
            "vehicle_not_uniquely_resolved" -> Text("تعذر تثبيت تعريف السيارة بشكل فريد. أعد مطابقة بيانات المركبة.", color = MaterialTheme.colorScheme.error)
        }
        if (status == "matched") {
            Text(disclaimer, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.error)
        }
        Text("ملاحظة: لا تستبدل أي قطعة اعتماداً على الكود وحده. افحص شروط تسجيل العطل والبيانات الحية والأسلاك والتغذية حسب دليل الشركة.", style = MaterialTheme.typography.bodySmall)
    }
}

@Composable
private fun DtcResultCard(record: DtcRecord) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("${record.code} — ${record.title}", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
            Text("النظام: ${record.system.ifBlank { "غير محدد بالمصدر" }}")
            Text(record.interpretation)
            if (record.note.isNotBlank()) Text(record.note, style = MaterialTheme.typography.bodySmall)
            if (record.symptoms.isNotBlank()) Text("الأعراض المرتبطة بالمصدر: ${record.symptoms}", style = MaterialTheme.typography.bodySmall)
            if (record.enableConditions.isNotBlank()) Text("شروط تسجيل الكود: ${record.enableConditions}", style = MaterialTheme.typography.bodySmall)
            Text("النطاق: ${if (record.scope == "generic") "عام" else "خاص بالشركة"} | الثقة: ${record.confidence} | انطباق السيارة: ${record.fitmentConfidence}", style = MaterialTheme.typography.bodySmall)
            if (record.ecuId.isNotBlank()) Text("وحدة التحكم ECU ID: ${record.ecuId}", style = MaterialTheme.typography.bodySmall)
            if (record.steps.isNotEmpty()) {
                Divider()
                Text("خطوات التشخيص المنشورة", fontWeight = FontWeight.SemiBold)
                record.steps.forEach { step ->
                    Text("${step.order}. ${step.procedure}")
                    if (step.expected.isNotBlank()) Text("النتيجة المتوقعة: ${step.expected}", style = MaterialTheme.typography.bodySmall)
                    if (step.interpretation.isNotBlank()) Text("التفسير: ${step.interpretation}", style = MaterialTheme.typography.bodySmall)
                    Text("ثقة الخطوة: ${step.confidence} | المصدر: ${step.sourceTitle} — ${step.publisher}", style = MaterialTheme.typography.labelSmall)
                    if (step.sourceUrl.isNotBlank()) Text(step.sourceUrl, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                }
            } else Text("لا توجد خطوات فحص منشورة ومعتمدة لهذا التطابق بعد. لا يتم توليد خطوات أو قيم قياس من التخمين.", style = MaterialTheme.typography.bodySmall)
            Divider()
            Text("مصدر تعريف الكود: ${record.sourceTitle} — ${record.publisher}", style = MaterialTheme.typography.bodySmall)
            if (record.sourceUrl.isNotBlank()) Text(record.sourceUrl, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.primary)
            if (record.fitmentSourceTitle.isNotBlank()) Text("مصدر انطباق السيارة: ${record.fitmentSourceTitle} — ${record.fitmentSourcePublisher}", style = MaterialTheme.typography.bodySmall)
            if (record.fitmentSourceUrl.isNotBlank()) Text(record.fitmentSourceUrl, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
        }
    }
}


@Composable
private fun CorrectionSubmissionScreen(token: String) {
    val api = remember { AdminReviewApi() }
    val scope = rememberCoroutineScope()
    val targetOptions = linkedMapOf(
        "fuse_positions" to "علبة الفيوزات",
        "relay_positions" to "مواقع الريليات",
        "connector_pinouts" to "أطراف الفيش",
        "component_tests" to "فحوصات المكونات",
        "component_fitments" to "مواقع المكونات"
    )
    val fieldOptions = mapOf(
        "fuse_positions" to listOf("fuse_number", "amperage_a", "physical_note", "function_text"),
        "relay_positions" to listOf("relay_number", "position_label", "physical_note", "relay_function"),
        "connector_pinouts" to listOf("pin_label", "terminal_function", "wire_color"),
        "component_tests" to listOf("expected_value", "procedure_text"),
        "component_fitments" to listOf("location_description")
    )
    var table by remember { mutableStateOf("fuse_positions") }
    var field by remember { mutableStateOf("amperage_a") }
    var tableMenu by remember { mutableStateOf(false) }
    var fieldMenu by remember { mutableStateOf(false) }
    var recordId by remember { mutableStateOf("") }
    var loadedValues by remember { mutableStateOf<org.json.JSONObject?>(null) }
    var loadingTarget by remember { mutableStateOf(false) }
    var oldValue by remember { mutableStateOf("") }
    var newValue by remember { mutableStateOf("") }
    var sourceId by remember { mutableStateOf("") }
    var sourceItems by remember { mutableStateOf<List<SourceDocument>>(emptyList()) }
    var sourceQuery by remember { mutableStateOf("") }
    var sourceMenu by remember { mutableStateOf(false) }
    var sourceLoading by remember { mutableStateOf(false) }
    var reason by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var succeeded by remember { mutableStateOf(false) }

    LaunchedEffect(token) {
        sourceLoading = true
        try { sourceItems = withContext(Dispatchers.IO) { api.sources(token) } }
        catch (e: Exception) { message = e.message ?: "تعذر تحميل سجل المصادر" }
        finally { sourceLoading = false }
    }

    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(9.dp)) {
        Text("اقتراح تصحيح معلومة فنية", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text("يرسل الاقتراح إلى قائمة المراجعة فقط. لا تتغير البيانات المنشورة قبل موافقة المسؤول.", style = MaterialTheme.typography.bodySmall)
        Box {
            OutlinedButton(onClick = { tableMenu = true }, modifier = Modifier.fillMaxWidth()) {
                Text("نوع السجل: ${targetOptions[table]}")
            }
            DropdownMenu(expanded = tableMenu, onDismissRequest = { tableMenu = false }) {
                targetOptions.forEach { (key, label) -> DropdownMenuItem(text = { Text(label) }, onClick = {
                    table = key
                    field = fieldOptions[key]?.firstOrNull().orEmpty()
                    loadedValues = null
                    oldValue = ""
                    tableMenu = false
                }) }
            }
        }
        Box {
            OutlinedButton(onClick = { fieldMenu = true }, modifier = Modifier.fillMaxWidth()) {
                Text("الحقل الفني: ${field.ifBlank { "اختر الحقل" }}")
            }
            DropdownMenu(expanded = fieldMenu, onDismissRequest = { fieldMenu = false }) {
                fieldOptions[table].orEmpty().forEach { option ->
                    DropdownMenuItem(text = { Text(option) }, onClick = {
                        field = option
                        oldValue = loadedValues?.opt(option)?.let { jsonLiteral(it) } ?: ""
                        fieldMenu = false
                    })
                }
            }
        }
        OutlinedTextField(recordId, { recordId = it.filter(Char::isDigit); loadedValues = null; oldValue = "" }, label = { Text("رقم السجل الفني") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        OutlinedButton(onClick = {
            loadingTarget = true; loadedValues = null; oldValue = ""; message = ""
            scope.launch {
                try {
                    val values = withContext(Dispatchers.IO) { api.targetValues(token, table, recordId.toInt()) }
                    loadedValues = values
                    oldValue = jsonLiteral(values.opt(field))
                    message = "تم تحميل القيمة الحالية من قاعدة البيانات."
                } catch (e: Exception) {
                    message = e.message ?: "تعذر تحميل السجل الفني"
                } finally { loadingTarget = false }
            }
        }, enabled = !loadingTarget && recordId.isNotBlank(), modifier = Modifier.fillMaxWidth()) {
            if (loadingTarget) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp) else Text("تحميل القيمة الحالية من قاعدة البيانات")
        }
        OutlinedTextField(oldValue, {}, readOnly = true, label = { Text("القيمة الحالية من قاعدة البيانات (JSON)") }, supportingText = { Text("تُحمّل مباشرة حتى لا يُرسل اقتراح على قيمة قديمة أو مخمّنة.") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(newValue, { newValue = it }, label = { Text("القيمة المقترحة بصيغة JSON") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(sourceQuery, { sourceQuery = it }, label = { Text("ابحث بعنوان المصدر أو الناشر أو رقم الوثيقة") },
            singleLine = true, modifier = Modifier.fillMaxWidth())
        OutlinedButton(onClick = {
            sourceLoading = true; sourceItems = emptyList(); sourceId = ""; sourceMenu = false; message = ""
            scope.launch {
                try { sourceItems = withContext(Dispatchers.IO) { api.sources(token, sourceQuery) } }
                catch (e: Exception) { message = e.message ?: "تعذر البحث في المصادر" }
                finally { sourceLoading = false }
            }
        }, enabled = !sourceLoading, modifier = Modifier.fillMaxWidth()) {
            Text(if (sourceLoading) "جارٍ البحث..." else "بحث في سجل المصادر")
        }
        Box {
            OutlinedButton(onClick = { sourceMenu = true }, enabled = !sourceLoading && sourceItems.isNotEmpty(), modifier = Modifier.fillMaxWidth()) {
                val selectedSource = sourceItems.firstOrNull { it.id.toString() == sourceId }
                Text(if (sourceLoading) "تحميل سجل المصادر..." else selectedSource?.let { "المصدر: ${it.title} — ${it.publisher} (#${it.id})" } ?: "اختر المصدر المسجل بقاعدة البيانات")
            }
            DropdownMenu(expanded = sourceMenu, onDismissRequest = { sourceMenu = false }) {
                sourceItems.forEach { source ->
                    DropdownMenuItem(text = { Text("${source.title} — ${source.publisher} (#${source.id})") }, onClick = {
                        sourceId = source.id.toString(); sourceMenu = false
                    })
                }
            }
        }
        if (!sourceLoading && sourceItems.isEmpty()) Text(
            if (sourceQuery.isBlank()) "لا توجد مصادر مسجلة. لا يمكن إرسال اقتراح دون مصدر مسجل." else "لم نعثر على مصدر مطابق. جرّب عنواناً أو ناشراً آخر.",
            color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
        OutlinedTextField(reason, { reason = it }, label = { Text("سبب التصحيح ودليل المطابقة") }, minLines = 3, modifier = Modifier.fillMaxWidth())
        Button(onClick = {
            message = ""; succeeded = false; busy = true
            scope.launch {
                try {
                    val oldParsed = org.json.JSONTokener(oldValue.trim()).nextValue()
                    val newParsed = org.json.JSONTokener(newValue.trim()).nextValue()
                    val response = withContext(Dispatchers.IO) {
                        api.submit(token, CorrectionSubmission(
                            targetTable = table,
                            targetRecordId = recordId.toInt(),
                            fieldPath = field,
                            oldValue = oldParsed,
                            proposedNewValue = newParsed,
                            sourceId = sourceId.toInt(),
                            reason = reason
                        ))
                    }
                    message = "تم إرسال الاقتراح رقم ${response.optInt("proposal_id")} إلى المراجعة. لم تُنشر القيمة بعد."
                    succeeded = true
                    recordId = ""; loadedValues = null; oldValue = ""; newValue = ""; reason = ""
                } catch (e: Exception) {
                    message = e.message ?: "تعذر إرسال الاقتراح. تحقق من القيم المدخلة."
                } finally { busy = false }
            }
        }, enabled = !busy && loadedValues != null && recordId.isNotBlank() && sourceId.isNotBlank() && oldValue.isNotBlank() && newValue.isNotBlank() && reason.trim().length >= 5,
            modifier = Modifier.fillMaxWidth()) {
            if (busy) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp) else Text("إرسال الاقتراح للمراجعة")
        }
        if (message.isNotBlank()) Text(message, color = if (succeeded) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.error)
    }
}

@Composable
private fun AdminCorrectionReview(token: String) {
    val api = remember { AdminReviewApi() }
    val scope = rememberCoroutineScope()
    var items by remember { mutableStateOf<List<CorrectionProposal>>(emptyList()) }
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var notice by remember { mutableStateOf("") }
    var selected by remember { mutableStateOf<CorrectionProposal?>(null) }
    var approve by remember { mutableStateOf(true) }
    var reason by remember { mutableStateOf("") }
    fun refresh() { loading = true; error = ""; scope.launch { try { items = withContext(Dispatchers.IO) { api.pending(token) }; notice = "تم تحديث قائمة المراجعة." } catch (e: Exception) { error = e.message ?: "تعذر تحميل المقترحات" } finally { loading = false } } }
    LaunchedEffect(token) { refresh() }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("مراجعة التصحيحات الفنية", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text("لا تُنشر أي معلومة قبل مراجعة المسؤول. تحقق من السيارة والمصدر قبل الاعتماد.", style = MaterialTheme.typography.bodySmall)
        Row(verticalAlignment = Alignment.CenterVertically) { Text("مقترحات معلقة: ${items.size}", modifier = Modifier.weight(1f)); OutlinedButton(onClick = { refresh() }, enabled = !loading) { Text("تحديث") } }
        if (loading) CircularProgressIndicator(Modifier.size(24.dp))
        if (error.isNotBlank()) Text(error, color = MaterialTheme.colorScheme.error)
        if (notice.isNotBlank()) Text(notice, color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.bodySmall)
        if (!loading && items.isEmpty() && error.isBlank()) Text("لا توجد مقترحات معلقة حالياً.")
        items.forEach { item ->
            Card(Modifier.fillMaxWidth()) { Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("مقترح #${item.id} — ${item.table}", fontWeight = FontWeight.Bold)
                Text("السجل: ${item.recordId} | الحقل: ${item.field}", style = MaterialTheme.typography.bodySmall)
                Text("القيمة الحالية: ${item.oldValue}")
                Text("القيمة المقترحة: ${item.newValue}", color = MaterialTheme.colorScheme.primary)
                Text("المصدر: ${item.sourceTitle} — ${item.sourcePublisher}", style = MaterialTheme.typography.bodySmall)
                if (item.sourceUrl.isNotBlank()) Text(item.sourceUrl, style = MaterialTheme.typography.bodySmall)
                if (item.reason.isNotBlank()) Text("سبب الاقتراح: ${item.reason}", style = MaterialTheme.typography.bodySmall)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { selected = item; approve = true; reason = "" }, modifier = Modifier.weight(1f)) { Text("مراجعة واعتماد") }
                    OutlinedButton(onClick = { selected = item; approve = false; reason = "" }, modifier = Modifier.weight(1f)) { Text("رفض") }
                }
            } }
        }
    }
    AdminDtcReviewQueue(token)
    AdminDtcEvidenceLinker(token)
    selected?.let { item -> AlertDialog(onDismissRequest = { selected = null }, title = { Text(if (approve) "تأكيد اعتماد التصحيح" else "تأكيد رفض التصحيح") }, text = {
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("المقترح #${item.id}: ${item.field}")
            Text("${item.oldValue}  ←  ${item.newValue}")
            Text("تأكد من مطابقة المصدر ورقم السيارة/الفئة قبل اتخاذ القرار.", style = MaterialTheme.typography.bodySmall)
            OutlinedTextField(reason, { reason = it }, label = { Text("سبب قرار المراجعة (5 أحرف على الأقل)") }, minLines = 2)
        }
    }, confirmButton = { TextButton(onClick = { if (reason.trim().length >= 5) { val id = item.id; val decision = approve; val why = reason.trim(); selected = null; loading = true; scope.launch { try { withContext(Dispatchers.IO) { api.decide(token, id, decision, why) }; notice = if (decision) "تم اعتماد التصحيح وتطبيقه." else "تم رفض المقترح دون تغيير البيانات الفنية."; refresh() } catch (e: Exception) { error = e.message ?: "تعذر حفظ القرار"; loading = false } } } }, enabled = reason.trim().length >= 5) { Text(if (approve) "اعتماد نهائي" else "تأكيد الرفض") } }, dismissButton = { TextButton(onClick = { selected = null }) { Text("إلغاء") } }) }
}


@Composable
private fun AdminDtcReviewQueue(token: String) {
    val api = remember { AdminDtcReviewApi() }
    val scope = rememberCoroutineScope()
    var records by remember { mutableStateOf<List<org.json.JSONObject>>(emptyList()) }
    var selected by remember { mutableStateOf<org.json.JSONObject?>(null) }
    var detail by remember { mutableStateOf<org.json.JSONObject?>(null) }
    var filter by remember { mutableStateOf("all") }
    var code by remember { mutableStateOf("") }
    var loading by remember { mutableStateOf(false) }
    var decisionBusy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var notice by remember { mutableStateOf("") }
    var decisionAction by remember { mutableStateOf("") }
    var decisionReason by remember { mutableStateOf("") }

    fun refresh() {
        loading = true; error = ""
        scope.launch {
            try {
                val result = withContext(Dispatchers.IO) { api.queue(token, filter, code) }
                records = (0 until result.length()).mapNotNull { result.optJSONObject(it) }
            } catch (e: Exception) { error = e.message ?: "تعذر تحميل قائمة DTC" }
            finally { loading = false }
        }
    }

    fun submitDecision() {
        val item = selected ?: return
        val type = item.optString("entity_type")
        val id = item.optInt("record_id")
        val action = decisionAction
        val reason = decisionReason.trim()
        if (reason.length < 8 || id <= 0 || action !in setOf("approve", "reject")) return
        decisionBusy = true; error = ""
        scope.launch {
            try {
                val result = withContext(Dispatchers.IO) {
                    if (action == "approve") api.approve(token, type, id, reason)
                    else api.reject(token, type, id, reason)
                }
                notice = if (result.optString("status") == "approved")
                    "تم اعتماد السجل ونشره بعد تسجيل القرار." else "تم رفض السجل دون تغيير محتواه الفني."
                decisionAction = ""; decisionReason = ""; selected = null; detail = null
                refresh()
            } catch (e: Exception) {
                error = e.message ?: "تعذر حفظ قرار المراجعة"
            } finally { decisionBusy = false }
        }
    }

    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Divider()
        Text("مراجعة أكواد الأعطال DTC", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text("اعتماد أو رفض السجل يتطلب مراجعة المصدر ونطاق السيارة وECU. كل قرار يُسجل في سجل التدقيق.", style = MaterialTheme.typography.bodySmall)
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            listOf("all" to "الكل", "catalog" to "تعريف", "fitment" to "انطباق", "step" to "خطوات").forEach { (value, label) ->
                FilterChip(selected = filter == value, onClick = { filter = value; refresh() }, label = { Text(label) })
            }
        }
        OutlinedTextField(code, { code = it.uppercase().filter { ch -> ch.isLetterOrDigit() }.take(16) },
            label = { Text("تصفية برمز العطل (اختياري)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("السجلات: ${records.size}", modifier = Modifier.weight(1f))
            OutlinedButton(onClick = { refresh() }, enabled = !loading) { Text("بحث / تحديث") }
        }
        if (notice.isNotBlank()) Text(notice, color = MaterialTheme.colorScheme.primary)
        if (loading) CircularProgressIndicator(Modifier.size(22.dp))
        if (error.isNotBlank()) Text(error, color = MaterialTheme.colorScheme.error)
        if (!loading && records.isEmpty() && error.isBlank()) Text("لا توجد سجلات معلقة ضمن هذا المرشح.", style = MaterialTheme.typography.bodySmall)
        records.forEach { item ->
            val type = item.optString("entity_type")
            val recordId = item.optInt("record_id")
            Card(onClick = {
                selected = item; detail = null; error = ""
                scope.launch {
                    try { detail = withContext(Dispatchers.IO) { api.detail(token, type, recordId) } }
                    catch (e: Exception) { error = e.message ?: "تعذر تحميل تفاصيل السجل" }
                }
            }, modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text("${item.optString("code")} · ${when(type) { "catalog" -> "تعريف الكود"; "fitment" -> "انطباق السيارة"; else -> "خطوة تشخيص" }} #$recordId", fontWeight = FontWeight.Bold)
                    Text(item.optString("summary", item.optString("interpretation")), style = MaterialTheme.typography.bodySmall, maxLines = 3)
                    Text("المصدر: ${item.optString("source_title")} — ${item.optString("publisher")}", style = MaterialTheme.typography.labelSmall)
                    Text("فتح التفاصيل", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelMedium)
                }
            }
        }
    }
    selected?.let { summary ->
        val full = detail
        AlertDialog(onDismissRequest = { if (!decisionBusy) { selected = null; detail = null } },
            title = { Text("تفاصيل ${summary.optString("code")} · ${summary.optString("entity_type")}") },
            text = {
                if (full == null) CircularProgressIndicator()
                else Column(Modifier.heightIn(max = 420.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    val keys = full.keys().asSequence().toList().filterNot { it in setOf("read_only", "entity_type", "record_id") }
                    Text("تفاصيل السجل المعروضة للقراءة فقط؛ لا يتغير السجل إلا بقرار اعتماد أو رفض موثق.",
                        style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.primary)
                    keys.forEach { key ->
                        val value = full.opt(key)
                        if (value != null && value != org.json.JSONObject.NULL && value.toString().isNotBlank()) {
                            Text(key.replace('_', ' '), fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.labelMedium)
                            Text(value.toString(), style = MaterialTheme.typography.bodySmall)
                        }
                    }
                    Text("لا تعتمد السجل إلا بعد مطابقة المصدر ونطاق السيارة وECU يدوياً.", color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
                }
            },
            confirmButton = {
                if (full != null) Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    TextButton(onClick = { decisionAction = "reject"; decisionReason = "" }, enabled = !decisionBusy) { Text("رفض") }
                    Button(onClick = { decisionAction = "approve"; decisionReason = "" }, enabled = !decisionBusy) { Text("اعتماد ونشر") }
                } else TextButton(onClick = { selected = null }) { Text("إغلاق") }
            },
            dismissButton = { TextButton(onClick = { selected = null; detail = null }, enabled = !decisionBusy) { Text("إغلاق") } })
    }
    if (decisionAction.isNotBlank() && selected != null) {
        AlertDialog(onDismissRequest = { if (!decisionBusy) decisionAction = "" },
            title = { Text(if (decisionAction == "approve") "تأكيد اعتماد ونشر السجل" else "تأكيد رفض السجل") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("القرار نهائي وسيُسجل في سجل التدقيق. اكتب سبباً واضحاً لا يقل عن 8 أحرف.", style = MaterialTheme.typography.bodySmall)
                    OutlinedTextField(decisionReason, { decisionReason = it.take(1000) },
                        label = { Text("سبب القرار") }, minLines = 2, modifier = Modifier.fillMaxWidth())
                }
            },
            confirmButton = {
                Button(onClick = { submitDecision() }, enabled = !decisionBusy && decisionReason.trim().length >= 8) {
                    if (decisionBusy) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
                    else Text(if (decisionAction == "approve") "تأكيد الاعتماد" else "تأكيد الرفض")
                }
            },
            dismissButton = { TextButton(onClick = { decisionAction = "" }, enabled = !decisionBusy) { Text("رجوع") } })
    }
}

@Composable
private fun AdminDtcEvidenceLinker(token: String) {
    val api = remember { iq.aiden.app.auth.AdminDtcEvidenceLinkApi() }
    val scope = rememberCoroutineScope()
    var candidates by remember { mutableStateOf<List<org.json.JSONObject>>(emptyList()) }
    var evidence by remember { mutableStateOf<List<org.json.JSONObject>>(emptyList()) }
    var selectedStepId by remember { mutableStateOf(0) }
    var selectedEvidenceId by remember { mutableStateOf(0) }
    var codeFilter by remember { mutableStateOf("") }
    var reason by remember { mutableStateOf("") }
    var chassisConfirmed by remember { mutableStateOf(false) }
    var diagramConfirmed by remember { mutableStateOf(false) }
    var loading by remember { mutableStateOf(false) }
    var loadingEvidence by remember { mutableStateOf(false) }
    var submitting by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var notice by remember { mutableStateOf("") }

    fun refresh() {
        loading = true
        error = ""
        scope.launch {
            try {
                val result = withContext(Dispatchers.IO) { api.candidates(token, codeFilter) }
                candidates = (0 until result.length()).mapNotNull { result.optJSONObject(it) }
                evidence = emptyList()
                if (candidates.none { it.optInt("step_id") == selectedStepId }) selectedStepId = 0
                selectedEvidenceId = 0
            } catch (e: Exception) {
                error = e.message ?: "تعذر تحميل خطوات التشخيص والأدلة المعتمدة"
            } finally {
                loading = false
            }
        }
    }

    val selectedStep = candidates.firstOrNull { it.optInt("step_id") == selectedStepId }
    val matchingEvidence = selectedStep?.let { step ->
        evidence.filter { item ->
            fun same(key: String): Boolean =
                item.optString(key).trim().equals(step.optString(key).trim(), ignoreCase = true)
            item.optInt("source_id") == step.optInt("step_source_id") &&
                same("make_name") && same("model_name") && same("engine_code") &&
                same("market_code") && item.optInt("model_year") == step.optInt("model_year")
        }
    } ?: emptyList()
    val selectedEvidence = matchingEvidence.firstOrNull { it.optInt("evidence_id") == selectedEvidenceId }

    LaunchedEffect(token) { refresh() }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Divider()
        Text("ربط أدلة خطوات تشخيص DTC", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text(
            "اختر خطوة معتمدة، ثم دليلاً معتمداً مطابقاً للمصدر والسيارة. الخادم يعيد فحص كل الشروط قبل إنشاء رابط غير قابل للتعديل.",
            style = MaterialTheme.typography.bodySmall
        )
        OutlinedTextField(
            value = codeFilter,
            onValueChange = { codeFilter = it.uppercase().filter { ch -> ch.isLetterOrDigit() }.take(16) },
            label = { Text("تصفية برمز DTC (اختياري)") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth()
        )
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("خطوات تحتاج دليلاً: ${candidates.size}", modifier = Modifier.weight(1f))
            OutlinedButton(onClick = { refresh() }, enabled = !loading) { Text("تحديث") }
        }
        if (loading) CircularProgressIndicator(Modifier.size(22.dp))
        if (error.isNotBlank()) Text(error, color = MaterialTheme.colorScheme.error)
        if (notice.isNotBlank()) Text(notice, color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.bodySmall)
        if (!loading && candidates.isEmpty() && error.isBlank()) {
            Text("لا توجد خطوات معتمدة تنتظر دليلاً مباشراً ضمن هذا المرشح.", style = MaterialTheme.typography.bodySmall)
        }
        candidates.take(40).forEach { item ->
            val id = item.optInt("step_id")
            val isSelected = selectedStepId == id
            Card(
                modifier = Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(
                    containerColor = if (isSelected) MaterialTheme.colorScheme.secondaryContainer
                    else MaterialTheme.colorScheme.surfaceVariant
                )
            ) {
                Column(Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text("${item.optString("code")} · خطوة ${item.optInt("step_order")} · #$id", fontWeight = FontWeight.Bold)
                    Text("${item.optString("make_name")} ${item.optString("model_name")} ${item.optInt("model_year")} — ${item.optString("engine_code")} / ${item.optString("market_code")}", style = MaterialTheme.typography.bodySmall)
                    Text(item.optString("procedure_text"), style = MaterialTheme.typography.bodySmall, maxLines = 3)
                    Text("المصدر: ${item.optString("source_title")} — ${item.optString("publisher")}", style = MaterialTheme.typography.labelSmall)
                    TextButton(onClick = {
                        selectedStepId = id
                        selectedEvidenceId = 0
                        chassisConfirmed = false
                        diagramConfirmed = false
                        reason = ""
                        evidence = emptyList()
                        loadingEvidence = true
                        scope.launch {
                            try {
                                val rows = withContext(Dispatchers.IO) {
                                    api.approvedEvidence(token, item.optInt("step_source_id"))
                                }
                                evidence = (0 until rows.length()).mapNotNull { rows.optJSONObject(it) }
                                    .filter { it.optString("review_state") == "approved" && it.optString("source_state") == "active" }
                            } catch (e: Exception) {
                                error = e.message ?: "تعذر تحميل الأدلة المعتمدة للمصدر"
                            } finally {
                                loadingEvidence = false
                            }
                        }
                    }) { Text(if (isSelected) "الخطوة محددة" else "اختيار هذه الخطوة") }
                }
            }
        }
        if (candidates.size > 40) {
            Text("تُعرض أول 40 خطوة فقط هنا؛ استخدم مرشح رمز DTC للوصول إلى المطلوب.", style = MaterialTheme.typography.labelSmall)
        }
        if (selectedStep != null) {
            Divider()
            Text("الخطوة المختارة #$selectedStepId — ${selectedStep.optString("code")}", fontWeight = FontWeight.Bold)
            Text("الأدلة المعتمدة المطابقة: ${matchingEvidence.size}", style = MaterialTheme.typography.bodySmall)
            if (loadingEvidence) CircularProgressIndicator(Modifier.size(20.dp))
            if (!loadingEvidence && matchingEvidence.isEmpty()) {
                Text("لا يوجد دليل معتمد يطابق المصدر والشركة والموديل والسنة والمحرك والسوق. لا يمكن إنشاء الربط.", color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
            }
            matchingEvidence.forEach { item ->
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    RadioButton(
                        selected = selectedEvidenceId == item.optInt("evidence_id"),
                        onClick = { selectedEvidenceId = item.optInt("evidence_id") }
                    )
                    Column(Modifier.weight(1f)) {
                        Text("دليل #${item.optInt("evidence_id")} · ${item.optString("chassis_code")}", fontWeight = FontWeight.SemiBold)
                        Text("${item.optString("diagram_ref")} — إصدار ${item.optString("diagram_revision")}", style = MaterialTheme.typography.bodySmall)
                        Text("${item.optString("source_title")} · ${item.optString("source_page_ref")}", style = MaterialTheme.typography.labelSmall)
                    }
                }
            }
            if (selectedEvidence != null) {
                Text("قبل الربط: افتح صفحة المصدر نفسها وتحقق من رمز الشاصي ومرجع المخطط وإصداره، وليس فقط بيانات السجل.", color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(checked = chassisConfirmed, onCheckedChange = { chassisConfirmed = it })
                    Text("راجعت المصدر وأكدت رمز الشاصي")
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(checked = diagramConfirmed, onCheckedChange = { diagramConfirmed = it })
                    Text("راجعت المصدر وأكدت مرجع وإصدار المخطط")
                }
                OutlinedTextField(
                    value = reason,
                    onValueChange = { reason = it.take(900) },
                    label = { Text("سبب الربط وملخص المطابقة (16 حرفاً على الأقل)") },
                    minLines = 3,
                    modifier = Modifier.fillMaxWidth()
                )
                Button(
                    onClick = {
                        val stepId = selectedStepId
                        val evidenceId = selectedEvidenceId
                        val why = reason.trim()
                        submitting = true
                        error = ""
                        scope.launch {
                            try {
                                val result = withContext(Dispatchers.IO) {
                                    api.link(token, stepId, evidenceId, chassisConfirmed, diagramConfirmed, why)
                                }
                                notice = if (result.optString("status") == "linked")
                                    "تم ربط الدليل بالخطوة وتسجيل العملية في سجل التدقيق."
                                else "استجاب الخادم، لكن حالة الربط غير متوقعة: ${result.optString("status")}"
                                selectedStepId = 0
                                selectedEvidenceId = 0
                                reason = ""
                                chassisConfirmed = false
                                diagramConfirmed = false
                                refresh()
                            } catch (e: Exception) {
                                error = e.message ?: "تعذر إنشاء رابط الدليل"
                            } finally {
                                submitting = false
                            }
                        }
                    },
                    enabled = !submitting && !loading && !loadingEvidence && selectedEvidence != null &&
                        chassisConfirmed && diagramConfirmed && reason.trim().length >= 16,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    if (submitting) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
                    else Text("تأكيد الربط وتسجيله")
                }
            }
        }
    }
}

