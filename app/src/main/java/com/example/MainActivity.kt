package com.example

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Bundle
import android.provider.MediaStore
import android.webkit.GeolocationPermissions
import android.webkit.JavascriptInterface
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.core.content.FileProvider
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.lifecycle.lifecycleScope
import com.example.data.*
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

class MainActivity : ComponentActivity() {

    private lateinit var webView: WebView
    private var filePathCallback: ValueCallback<Array<Uri>>? = null
    private var cameraImageUri: Uri? = null

    // Room Database persistence objects
    private lateinit var database: AppDatabase
    private lateinit var repository: WardrobeRepository

    // Pending geolocation callback while waiting for runtime permission
    private var pendingGeoOrigin: String? = null
    private var pendingGeoCallback: GeolocationPermissions.Callback? = null

    // Simulated cities weather database for Colombian retail alignment
    private val cities = listOf(
        WeatherInfo("Medellín", "Colombia", 22.0, "Soleado", "☀️", 12.0, 55),
        WeatherInfo("Bogotá", "Colombia", 14.5, "Nublado", "☁️", 10.0, 78),
        WeatherInfo("Madrid", "España", 24.0, "Soleado", "☀️", 8.0, 42),
        WeatherInfo("Buenos Aires", "Argentina", 18.0, "Nublado", "☁️", 15.0, 60),
        WeatherInfo("Ciudad de México", "México", 21.5, "Lluvia", "🌧️", 9.0, 85),
        WeatherInfo("Nueva York", "EE.UU.", 8.0, "Nieve", "❄️", 22.0, 90),
        WeatherInfo("Londres", "Reino Unido", 12.0, "Lluvia", "🌧️", 18.0, 92)
    )

    data class WeatherInfo(
        val city: String,
        val country: String,
        val tempCelsius: Double,
        val condition: String,
        val icon: String,
        val windSpeedKmh: Double,
        val humidityPercent: Int
    )

    // File chooser launcher supporting both camera capture and gallery selections
    private val fileChooserLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (result.resultCode == Activity.RESULT_OK) {
            val data = result.data
            val results: Array<Uri>? = if (cameraImageUri != null && isCameraResultValid()) {
                arrayOf(cameraImageUri!!)
            } else if (data != null) {
                val dataString = data.dataString
                val clipData = data.clipData
                if (clipData != null) {
                    Array(clipData.itemCount) { i -> clipData.getItemAt(i).uri }
                } else if (dataString != null) {
                    arrayOf(Uri.parse(dataString))
                } else {
                    null
                }
            } else {
                null
            }
            filePathCallback?.onReceiveValue(results)
        } else {
            filePathCallback?.onReceiveValue(null)
        }
        filePathCallback = null
    }

    private fun isCameraResultValid(): Boolean {
        return try {
            val contentResolver = contentResolver
            contentResolver.openInputStream(cameraImageUri!!).use { inputStream ->
                inputStream != null && inputStream.available() > 0
            }
        } catch (e: Exception) {
            false
        }
    }

    // Runtime permission launcher for GPS (Android 6+)
    private val locationPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { permissions ->
        val fineGranted = permissions[Manifest.permission.ACCESS_FINE_LOCATION] == true
        val coarseGranted = permissions[Manifest.permission.ACCESS_COARSE_LOCATION] == true
        val granted = fineGranted || coarseGranted

        pendingGeoCallback?.invoke(pendingGeoOrigin, granted, false)
        pendingGeoOrigin = null
        pendingGeoCallback = null
    }

    // Runtime permission launcher for Camera (Android 6+)
    private val cameraPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            launchFileChooserIntent(true)
        } else {
            launchFileChooserIntent(false)
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Clear any translucent system bar flags imposed by vendor OS themes (MIUI, EMUI, OneUI)
        window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_TRANSLUCENT_NAVIGATION)
        window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_TRANSLUCENT_STATUS)
        window.addFlags(android.view.WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS)

        // Paint system navigation bar in solid Mint Green and status bar in light background
        window.navigationBarColor = android.graphics.Color.parseColor("#e6f4f1")
        window.statusBarColor = android.graphics.Color.parseColor("#f0fdf4")
        
        // Enforce DecorFitsSystemWindows so Android keeps layout bounds strictly above the system navigation bar
        androidx.core.view.WindowCompat.setDecorFitsSystemWindows(window, true)

        WindowInsetsControllerCompat(window, window.decorView).apply {
            isAppearanceLightNavigationBars = true
            isAppearanceLightStatusBars = true
        }

        // Initialize Room persistence database and repository
        database = AppDatabase.getDatabase(applicationContext)
        repository = WardrobeRepository(database.wardrobeDao())
        lifecycleScope.launch(Dispatchers.IO) {
            repository.prepopulateIfEmpty()
        }

        val rootLayout = android.widget.LinearLayout(this).apply {
            orientation = android.widget.LinearLayout.VERTICAL
            layoutParams = android.view.ViewGroup.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                android.view.ViewGroup.LayoutParams.MATCH_PARENT
            )
            setBackgroundColor(android.graphics.Color.parseColor("#e6f4f1"))
        }

        webView = WebView(this).apply {
            layoutParams = android.widget.LinearLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                0,
                1.0f
            )
        }

        rootLayout.addView(webView)
        setContentView(rootLayout)

        ViewCompat.setOnApplyWindowInsetsListener(rootLayout) { _, insets ->
            val systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            rootLayout.setPadding(0, systemBars.top, 0, systemBars.bottom)
            insets
        }

        val settings = webView.settings
        settings.javaScriptEnabled = true
        settings.domStorageEnabled = true
        settings.databaseEnabled = true
        settings.allowFileAccess = true
        settings.allowContentAccess = true
        settings.loadWithOverviewMode = true
        settings.useWideViewPort = true
        settings.textZoom = 100
        settings.mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW

        // Enable HTML5 Geolocation API for the WebView
        settings.setGeolocationEnabled(true)

        // Allow CORS and file system calls
        settings.allowFileAccessFromFileURLs = true
        settings.allowUniversalAccessFromFileURLs = true

        // Register AetherApp native Javascript bridge
        webView.addJavascriptInterface(AetherBridge(java.lang.ref.WeakReference(this), java.lang.ref.WeakReference(webView)), "AetherApp")

        webView.webViewClient = object : WebViewClient() {
            @Deprecated("Deprecated in Java")
            override fun shouldOverrideUrlLoading(view: WebView?, url: String?): Boolean {
                if (url != null && (url.startsWith("http://") || url.startsWith("https://") || url.startsWith("file://"))) {
                    view?.loadUrl(url)
                    return true
                }
                return false
            }
        }

        webView.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                webView: WebView?,
                filePathCallback: ValueCallback<Array<Uri>>?,
                fileChooserParams: FileChooserParams?
            ): Boolean {
                this@MainActivity.filePathCallback?.onReceiveValue(null)
                this@MainActivity.filePathCallback = filePathCallback

                val allowMultiple = fileChooserParams?.mode == WebChromeClient.FileChooserParams.MODE_OPEN_MULTIPLE

                val hasCamera = ContextCompat.checkSelfPermission(
                    this@MainActivity, Manifest.permission.CAMERA
                ) == PackageManager.PERMISSION_GRANTED

                if (hasCamera) {
                    launchFileChooserIntent(true, allowMultiple)
                } else {
                    cameraPermissionLauncher.launch(Manifest.permission.CAMERA)
                }
                return true
            }

            override fun onGeolocationPermissionsShowPrompt(
                origin: String?,
                callback: GeolocationPermissions.Callback?
            ) {
                val hasFine = ContextCompat.checkSelfPermission(
                    this@MainActivity, Manifest.permission.ACCESS_FINE_LOCATION
                ) == PackageManager.PERMISSION_GRANTED

                val hasCoarse = ContextCompat.checkSelfPermission(
                    this@MainActivity, Manifest.permission.ACCESS_COARSE_LOCATION
                ) == PackageManager.PERMISSION_GRANTED

                if (hasFine || hasCoarse) {
                    callback?.invoke(origin, true, false)
                } else {
                    pendingGeoOrigin = origin
                    pendingGeoCallback = callback
                    locationPermissionLauncher.launch(
                        arrayOf(
                            Manifest.permission.ACCESS_FINE_LOCATION,
                            Manifest.permission.ACCESS_COARSE_LOCATION
                        )
                    )
                }
            }
        }

        // Load the local HTML index asset file
        webView.loadUrl("file:///android_asset/index.html")

        webView.post {
            // requestLocationPermissionIfNeeded()
        }
    }

    private fun launchFileChooserIntent(includeCamera: Boolean, allowMultiple: Boolean = false) {
        val galleryIntent = Intent(Intent.ACTION_GET_CONTENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "image/*"
            if (allowMultiple) {
                putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
            }
        }

        val intents = mutableListOf<Intent>()
        
        if (includeCamera) {
            val cameraIntent = Intent(MediaStore.ACTION_IMAGE_CAPTURE)
            val photoFile = File(externalCacheDir, "camera_photo_${System.currentTimeMillis()}.jpg")
            cameraImageUri = FileProvider.getUriForFile(
                this,
                "com.aistudio.dressyourself.kbpyqr.fileprovider",
                photoFile
            )
            cameraIntent.putExtra(MediaStore.EXTRA_OUTPUT, cameraImageUri)
            intents.add(cameraIntent)
        }

        val chooserIntent = Intent(Intent.ACTION_CHOOSER).apply {
            putExtra(Intent.EXTRA_INTENT, galleryIntent)
            putExtra(Intent.EXTRA_TITLE, if (allowMultiple) "Cargar o tomar fotos de prendas" else "Selecciona o toma foto de la prenda")
            if (intents.isNotEmpty()) {
                putExtra(Intent.EXTRA_INITIAL_INTENTS, intents.toTypedArray())
            }
        }

        fileChooserLauncher.launch(chooserIntent)
    }

    private fun requestLocationPermissionIfNeeded() {
        val hasFine = ContextCompat.checkSelfPermission(
            this, Manifest.permission.ACCESS_FINE_LOCATION
        ) == PackageManager.PERMISSION_GRANTED

        val hasCoarse = ContextCompat.checkSelfPermission(
            this, Manifest.permission.ACCESS_COARSE_LOCATION
        ) == PackageManager.PERMISSION_GRANTED

        if (!hasFine && !hasCoarse) {
            locationPermissionLauncher.launch(
                arrayOf(
                    Manifest.permission.ACCESS_FINE_LOCATION,
                    Manifest.permission.ACCESS_COARSE_LOCATION
                )
            )
        }
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (webView.canGoBack()) {
            webView.goBack()
        } else {
            super.onBackPressed()
        }
    }

    override fun onDestroy() {
        if (::webView.isInitialized) {
            webView.removeJavascriptInterface("AetherApp")
            (webView.parent as? android.view.ViewGroup)?.removeView(webView)
            webView.destroy()
        }
        super.onDestroy()
    }

    fun deliverResponse(callId: String, responseJson: String) {
        lifecycleScope.launch(Dispatchers.Main) {
            val cleanCallId = callId.replace("[^a-zA-Z0-9_]".toRegex(), "")
            val escapedJson = responseJson.replace("\\", "\\\\").replace("'", "\\'")
            if (::webView.isInitialized) {
                webView.evaluateJavascript("window.AetherAppResponse('$cleanCallId', '$escapedJson')", null)
            }
        }
    }

    // --- AETHER-APP JS/KOTLIN IPC BRIDGE ---
    class AetherBridge(
        private val activityRef: java.lang.ref.WeakReference<MainActivity>,
        private val webViewRef: java.lang.ref.WeakReference<android.webkit.WebView>
    ) {
        @JavascriptInterface
        fun openGalleryPicker() {
            val activity = activityRef.get() ?: return
            activity.runOnUiThread {
                val hasCamera = ContextCompat.checkSelfPermission(
                    activity, Manifest.permission.CAMERA
                ) == PackageManager.PERMISSION_GRANTED

                if (hasCamera) {
                    activity.launchFileChooserIntent(true, true)
                } else {
                    activity.cameraPermissionLauncher.launch(Manifest.permission.CAMERA)
                }
            }
        }
        @JavascriptInterface
        fun postMessage(callId: String, url: String, payloadJson: String?) {
            val activity = activityRef.get() ?: return
            val webView = webViewRef.get() ?: return
            activity.lifecycleScope.launch(Dispatchers.IO) {
                try {
                    val uri = Uri.parse("file://localhost$url")
                    val path = uri.path ?: ""
                    val payload = if (payloadJson != null) JSONObject(payloadJson) else null
                    val method = payload?.optString("method") ?: "GET"
                    val body = payload?.optString("body")

                    val result = when {
                        path.contains("/api/clothes") -> {
                            if (method == "POST") {
                                handlePostClothes(body)
                            } else {
                                handleGetClothes(uri)
                            }
                        }
                        path.contains("/api/outfits") -> {
                            if (path.contains("/rate")) {
                                handleRateOutfit(body)
                            } else if (method == "POST") {
                                handlePostOutfits(body)
                            } else if (method == "DELETE") {
                                handleDeleteOutfit(uri)
                            } else {
                                handleGetOutfits()
                            }
                        }
                        path.contains("/api/pedido/status") -> {
                            handleGetOrders()
                        }
                        path.contains("/api/clima") -> {
                            handleGetClima(uri)
                        }
                        path.contains("/api/recommend") -> {
                            handleGetRecommendations(uri)
                        }
                        path.contains("/api/scan") -> {
                            handleScanClothe(body)
                        }
                        path.contains("/api/auth/google") -> {
                            handleGoogleSignIn(body)
                        }
                        path.contains("/api/auth/email") -> {
                            handleEmailAuth(body)
                        }
                        path.contains("/api/auth/token") -> {
                            handleFirebaseToken(body)
                        }
                        path.contains("/api/sync/ratings") -> {
                            handleSyncRatings(body)
                        }
                        else -> {
                            JSONObject().apply {
                                put("ok", false)
                                put("status", 404)
                                put("body", "Endpoint not found: $path")
                            }
                        }
                    }
                    deliverResponse(callId, result.toString())
                } catch (e: Exception) {
                    val errJson = JSONObject().apply {
                        put("ok", false)
                        put("status", 500)
                        put("body", "Internal server error: ${e.message}")
                    }
                    deliverResponse(callId, errJson.toString())
                }
            }
        }

        private fun deliverResponse(callId: String, responseJson: String) {
            val activity = activityRef.get() ?: return
            val webView = webViewRef.get() ?: return
            val cleanCallId = callId.replace("[^a-zA-Z0-9_]".toRegex(), "")
            activity.deliverResponse(cleanCallId, responseJson)
        }

        private suspend fun handleGoogleSignIn(body: String?): JSONObject {
            return JSONObject().apply {
                put("ok", true)
                put("status", 200)
                put("body", JSONObject().apply { put("success", true); put("message", "Google Sign-In initialized (IPC)") })
            }
        }

        private suspend fun handleEmailAuth(body: String?): JSONObject {
            return JSONObject().apply {
                put("ok", true)
                put("status", 200)
                put("body", JSONObject().apply { put("success", true); put("message", "Email Auth processed (IPC)") })
            }
        }

        private suspend fun handleFirebaseToken(body: String?): JSONObject {
            return JSONObject().apply {
                put("ok", true)
                put("status", 200)
                put("body", JSONObject().apply { put("success", true); put("message", "Firebase Token received (IPC)") })
            }
        }

        private suspend fun handleSyncRatings(body: String?): JSONObject {
            return JSONObject().apply {
                put("ok", true)
                put("status", 200)
                put("body", JSONObject().apply { put("success", true); put("message", "Ratings silent sync configured (IPC)") })
            }
        }

        private suspend fun handleGetClothes(uri: Uri): JSONObject {
            val activity = activityRef.get() ?: return JSONObject()
            val webView = webViewRef.get() ?: return JSONObject()
            val ownedParam = uri.getQueryParameter("owned")
            val clothes = if (ownedParam == "true") {
                activity.repository.getOwnedClothes()
            } else if (ownedParam == "false") {
                activity.repository.getShopClothes()
            } else {
                activity.repository.getAllClothes()
            }
            val jsonArray = JSONArray()
            for (item in clothes) {
                jsonArray.put(item.toJsJson())
            }
            return JSONObject().apply {
                put("ok", true)
                put("status", 200)
                put("body", jsonArray)
            }
        }

        private suspend fun handlePostClothes(body: String?): JSONObject {
            val activity = activityRef.get() ?: return JSONObject()
            val webView = webViewRef.get() ?: return JSONObject()
            val json = try { JSONObject(body ?: "") } catch (e: Exception) {
                return JSONObject().apply { put("ok", false); put("status", 400); put("body", "Invalid or missing JSON body") }
            }

            val id = json.optInt("id", 0)
            if (id > 0) {
                val existing = activity.repository.getClotheById(id) ?: return JSONObject().apply {
                    put("ok", false); put("status", 400); put("body", "Garment not found")
                }
                val updated = existing.copy(isPurchased = json.optInt("is_owned", 0) == 1)
                activity.repository.insertClothe(updated)
                return JSONObject().apply { put("ok", true); put("status", 200); put("body", updated.toJsJson()) }
            }

            if (!json.has("name") || json.isNull("name") || json.optString("name").trim().isEmpty()) {
                return JSONObject().apply { put("ok", false); put("status", 400); put("body", "Invalid or missing JSON body") }
            }

            val name = json.getString("name")
            val imageUrl = json.optString("image_url")
            val categoryRaw = if (json.isNull("category")) "Top" else json.optString("category", "Top") ?: "Top"
            val subcategory = json.optString("subcategory", "Camiseta")
            val colorPrimary = json.optString("color_primary", "#FFFFFF")
            val colorName = json.optString("color_name", "Blanco")
            val pattern = json.optString("pattern", "Casual")
            val price = json.optDouble("price", 0.0).coerceAtLeast(0.0)
            val rating = json.optDouble("rating", 3.0).coerceIn(1.0, 5.0)
            val isOwned = json.optInt("is_owned", 1) == 1

            val mappedCategory = CategoryMapper.mapCategory(categoryRaw)

            val newClothe = ClotheItem(
                name = name,
                category = mappedCategory,
                subcategory = subcategory,
                color = colorPrimary,
                colorName = colorName,
                size = "M",
                style = pattern,
                imageUri = imageUrl,
                isPurchased = isOwned,
                price = price,
                storeName = "Zara",
                storeUrl = "https://www.zara.com",
                minTemp = 15.0,
                maxTemp = 30.0,
                rainFriendly = true
            )

            activity.repository.insertClothe(newClothe)

            return JSONObject().apply {
                put("ok", true)
                put("status", 201)
                put("body", newClothe.toJsJson())
            }
        }

        private suspend fun handleGetOutfits(): JSONObject {
            val activity = activityRef.get() ?: return JSONObject()
            val webView = webViewRef.get() ?: return JSONObject()
            val outfits = activity.repository.getAllOutfits()
            val jsonArray = JSONArray()
            for (outfit in outfits) {
                val top = activity.repository.getClotheById(outfit.topId)
                val bottom = activity.repository.getClotheById(outfit.bottomId)
                val outer = outfit.outerId?.let { activity.repository.getClotheById(it) }
                val footwear = activity.repository.getClotheById(outfit.footwearId)
                val accessory = outfit.accessoryId?.let { activity.repository.getClotheById(it) }

                val jsonObj = JSONObject().apply {
                    put("id", outfit.id)
                    put("name", outfit.name)
                    put("occasion", outfit.occasion)
                    put("top_name", top?.name)
                    put("top_image", top?.imageUri)
                    put("bottom_name", bottom?.name)
                    put("bottom_image", bottom?.imageUri)
                    put("outerwear_name", outer?.name)
                    put("outerwear_image", outer?.imageUri)
                    put("footwear_name", footwear?.name)
                    put("footwear_image", footwear?.imageUri)
                    put("accessory_name", accessory?.name)
                    put("accessory_image", accessory?.imageUri)
                }
                jsonArray.put(jsonObj)
            }
            return JSONObject().apply {
                put("ok", true)
                put("status", 200)
                put("body", jsonArray)
            }
        }

        private suspend fun handlePostOutfits(body: String?): JSONObject {
            val activity = activityRef.get() ?: return JSONObject()
            val webView = webViewRef.get() ?: return JSONObject()
            val json = try {
                if (body == null) {
                    return JSONObject().apply {
                        put("ok", false)
                        put("status", 400)
                        put("body", "Invalid or missing JSON body")
                    }
                }
                JSONObject(body)
            } catch (e: Exception) {
                return JSONObject().apply {
                    put("ok", false)
                    put("status", 400)
                    put("body", "Invalid or missing JSON body")
                }
            }

            if (!json.has("name") || json.isNull("name") || json.optString("name").trim().isEmpty() ||
                !json.has("top_id") || json.isNull("top_id") ||
                !json.has("bottom_id") || json.isNull("bottom_id") ||
                !json.has("footwear_id") || json.isNull("footwear_id")) {
                return JSONObject().apply {
                    put("ok", false)
                    put("status", 400)
                    put("body", "Missing or invalid required parameters")
                }
            }

            val name = json.getString("name")
            val occasion = json.optString("occasion", "Casual")
            val topId = json.getInt("top_id")
            val bottomId = json.getInt("bottom_id")
            val footwearId = json.getInt("footwear_id")
            val outerwearId = if (json.isNull("outerwear_id")) null else json.getInt("outerwear_id")
            val accessoryId = if (json.isNull("accessory_id")) null else json.getInt("accessory_id")

            // 4. Referential Integrity Validation
            val top = activity.repository.getClotheById(topId)
            val bottom = activity.repository.getClotheById(bottomId)
            val footwear = activity.repository.getClotheById(footwearId)

            if (top == null || bottom == null || footwear == null) {
                return JSONObject().apply {
                    put("ok", false)
                    put("status", 400)
                    put("body", "Invalid garment IDs: one or more referenced items do not exist.")
                }
            }

            val newOutfit = SavedOutfit(
                name = name,
                topId = topId,
                bottomId = bottomId,
                outerId = outerwearId,
                footwearId = footwearId,
                accessoryId = accessoryId,
                occasion = occasion,
                isShared = false
            )

            val generatedId = activity.repository.insertOutfit(newOutfit).toInt()

            val outer = outerwearId?.let { activity.repository.getClotheById(it) }
            val accessory = accessoryId?.let { activity.repository.getClotheById(it) }

            val returnedOutfit = JSONObject().apply {
                put("id", generatedId)
                put("name", newOutfit.name)
                put("occasion", newOutfit.occasion)
                put("top_name", top.name)
                put("top_image", top.imageUri)
                put("bottom_name", bottom.name)
                put("bottom_image", bottom.imageUri)
                put("outerwear_name", outer?.name)
                put("outerwear_image", outer?.imageUri)
                put("footwear_name", footwear.name)
                put("footwear_image", footwear.imageUri)
                put("accessory_name", accessory?.name)
                put("accessory_image", accessory?.imageUri)
            }

            return JSONObject().apply {
                put("ok", true)
                put("status", 201)
                put("body", returnedOutfit)
            }
        }

        private fun handleRateOutfit(body: String?): JSONObject {
            val activity = activityRef.get() ?: return JSONObject()
            val webView = webViewRef.get() ?: return JSONObject()
            var ratingValue = 5.0
            try {
                if (body != null) {
                    val json = JSONObject(body)
                    ratingValue = json.optDouble("rating", 5.0).coerceIn(1.0, 5.0)
                }
            } catch (e: Exception) {
                // Safely catch any JSONException or NullPointerException
            }
            return JSONObject().apply {
                put("ok", true)
                put("status", 200)
                put("body", JSONObject().apply {
                    put("success", true)
                    put("rating", ratingValue)
                    put("rating_count", 43)
                })
            }
        }

        private suspend fun handleDeleteOutfit(uri: Uri): JSONObject {
            val activity = activityRef.get() ?: return JSONObject()
            val webView = webViewRef.get() ?: return JSONObject()
            val path = uri.path ?: ""
            val idStr = path.substringAfterLast("/")
            val id = idStr.toIntOrNull()
            if (id == null) {
                return JSONObject().apply {
                    put("ok", false)
                    put("status", 404)
                    put("body", JSONObject().apply {
                        put("success", false)
                        put("message", "Outfit not found")
                    })
                }
            }
            val allOutfits = activity.repository.getAllOutfits()
            val target = allOutfits.find { it.id == id }
            if (target == null) {
                return JSONObject().apply {
                    put("ok", false)
                    put("status", 404)
                    put("body", JSONObject().apply {
                        put("success", false)
                        put("message", "Outfit not found")
                    })
                }
            }
            activity.repository.deleteOutfit(target)
            return JSONObject().apply {
                put("ok", true)
                put("status", 200)
                put("body", JSONObject().apply { put("success", true) })
            }
        }

        private suspend fun handleGetOrders(): JSONObject {
            val activity = activityRef.get() ?: return JSONObject()
            val webView = webViewRef.get() ?: return JSONObject()
            val orders = activity.repository.getAllOrders()
            val jsonArray = JSONArray()
            for (order in orders) {
                jsonArray.put(JSONObject().apply {
                    put("order_id", order.orderId)
                    put("store_name", order.storeName)
                    put("total_amount", order.totalAmount)
                    put("items_summary", order.itemsSummary)
                    put("status", order.status)
                    put("progress", order.progressPercent)
                })
            }
            return JSONObject().apply {
                put("ok", true)
                put("status", 200)
                put("body", jsonArray)
            }
        }

        private fun handleGetClima(uri: Uri): JSONObject {
            val activity = activityRef.get() ?: return JSONObject()
            val webView = webViewRef.get() ?: return JSONObject()
            val cityIndex = uri.getQueryParameter("city_index")?.toIntOrNull() ?: 0
            val weather = activity.cities.getOrElse(cityIndex) { activity.cities[0] }
            
            val weatherJson = JSONObject().apply {
                put("city", weather.city)
                put("temp", "${weather.tempCelsius.toInt()}°C")
                put("desc", weather.condition)
                put("details", JSONArray().apply {
                    put(JSONObject().apply { put("label", "Condición"); put("value", weather.condition) })
                    put(JSONObject().apply { put("label", "Humedad"); put("value", "${weather.humidityPercent}%") })
                    put(JSONObject().apply { put("label", "Viento"); put("value", "${weather.windSpeedKmh.toInt()} km/h") })
                })
            }
            return JSONObject().apply {
                put("ok", true)
                put("status", 200)
                put("body", weatherJson)
            }
        }

        private fun String.normalizeSeason(): String {
            val activity = activityRef.get() ?: return ""
            val webView = webViewRef.get() ?: return ""
            return this.lowercase()
                .replace("ñ", "n")
                .replace("á", "a")
                .replace("é", "e")
                .replace("í", "i")
                .replace("ó", "o")
                .replace("ú", "u")
                .trim()
        }

        private fun colorMatchesSeason(colorName: String, hexColor: String, colorSeason: String): Boolean {
            val activity = activityRef.get() ?: return false
            val webView = webViewRef.get() ?: return false
            val normSeason = colorSeason.normalizeSeason()
            val text = (colorName + " " + hexColor).lowercase()
            return when(normSeason) {
                "winter", "invierno" -> {
                    text.contains("dark") || text.contains("cool") || text.contains("black") || text.contains("white") ||
                    text.contains("oscuro") || text.contains("frio") || text.contains("negro") || text.contains("blanco") ||
                    hexColor.replace("#", "").trim().lowercase() == "121212" || hexColor.replace("#", "").trim().lowercase() == "ffffff"
                }
                "spring", "primavera" -> {
                    text.contains("light") || text.contains("warm") || text.contains("celeste") ||
                    text.contains("claro") || text.contains("calido")
                }
                "summer", "verano" -> {
                    text.contains("pastel") || text.contains("cool") || text.contains("grey") ||
                    text.contains("suave") || text.contains("frio") || text.contains("gris")
                }
                "autumn", "otono", "otoño" -> {
                    text.contains("brown") || text.contains("tan") || text.contains("olive") || text.contains("mustard") ||
                    text.contains("marron") || text.contains("cafe") || text.contains("oliva") || text.contains("mostaza")
                }
                else -> false
            }
        }

        private suspend fun handleGetRecommendations(uri: Uri): JSONObject {
            val activity = activityRef.get() ?: return JSONObject()
            val webView = webViewRef.get() ?: return JSONObject()
            
            val idsParam = uri.getQueryParameter("ids")
            if (idsParam != null) {
                val idStrings = idsParam.split(",").filter { it.trim().isNotEmpty() }
                val ids = idStrings.mapNotNull { it.toIntOrNull() }
                val garments = ids.mapNotNull { activity.repository.getClotheById(it) }
                
                if (garments.isEmpty()) {
                    return JSONObject().apply {
                        put("ok", true)
                        put("status", 200)
                        put("body", JSONObject().apply {
                            put("total_score", 0.0)
                            put("advice", "Arrastra prendas al lienzo para evaluar su compatibilidad.")
                        })
                    }
                }
                
                val cityIndex = uri.getQueryParameter("city_index")?.toIntOrNull() ?: 0
                val weather = activity.cities.getOrElse(cityIndex) { activity.cities[0] }
                val bodyShape = uri.getQueryParameter("body_shape") ?: "hourglass"
                val occasion = uri.getQueryParameter("occasion") ?: "Casual"
                val tone = uri.getQueryParameter("tone") ?: "classy"
                val emotion = uri.getQueryParameter("emotion") ?: "relaxed"
                
                // 1. Color Score
                var colorScore = 80.0
                if (garments.size > 1) {
                    var totalDist = 0.0
                    var count = 0
                    for (i in 0 until garments.size) {
                        for (j in i + 1 until garments.size) {
                            val c1 = garments[i].color.replace("#", "").trim().lowercase()
                            val c2 = garments[j].color.replace("#", "").trim().lowercase()
                            if (c1 == c2) {
                                totalDist += 200.0
                            } else if ((c1 == "121212" && c2 == "ffffff") || (c1 == "ffffff" && c2 == "121212")) {
                                totalDist += 441.67
                            } else {
                                try {
                                    if (c1.length == 6 && c2.length == 6) {
                                        val r1 = c1.substring(0, 2).toInt(16)
                                        val g1 = c1.substring(2, 4).toInt(16)
                                        val b1 = c1.substring(4, 6).toInt(16)
                                        val r2 = c2.substring(0, 2).toInt(16)
                                        val g2 = c2.substring(2, 4).toInt(16)
                                        val b2 = c2.substring(4, 6).toInt(16)
                                        totalDist += Math.sqrt(
                                            Math.pow((r1 - r2).toDouble(), 2.0) +
                                            Math.pow((g1 - g2).toDouble(), 2.0) +
                                            Math.pow((b1 - b2).toDouble(), 2.0)
                                        )
                                    } else {
                                        totalDist += 200.0
                                    }
                                } catch (e: Exception) {
                                    totalDist += 200.0
                                }
                            }
                            count++
                        }
                    }
                    val avgDist = if (count > 0) totalDist / count else 200.0
                    colorScore = 80.0 + (avgDist / 441.67) * 15.0
                } else {
                    colorScore = 100.0
                }
                colorScore = colorScore.coerceIn(50.0, 100.0)
                
                // 2. Style Score
                var styleScore = 85.0
                if (garments.size > 1) {
                    val styles = garments.map { it.style.trim().lowercase() }.distinct()
                    styleScore = when {
                        styles.size == 1 -> 98.0
                        styles.contains("formal") && styles.contains("casual") -> 75.0
                        else -> 85.0
                    }
                } else {
                    styleScore = 100.0
                }
                
                // 3. Weather Suitability Score
                var weatherScore = 90.0
                val temp = weather.tempCelsius
                val outOfRange = garments.any { temp < it.minTemp || temp > it.maxTemp }
                if (outOfRange) {
                    weatherScore -= 20.0
                }
                val isRaining = weather.condition.lowercase().contains("lluvia")
                if (isRaining && garments.any { !it.rainFriendly }) {
                    weatherScore -= 30.0
                }
                weatherScore = weatherScore.coerceIn(10.0, 100.0)
                
                // 4. Sector Coverage (Bonus/Penalty)
                var sectorBonus = 0.0
                val categories = garments.map { it.category.trim().lowercase() }
                val hasTop = categories.any { it == "top" || it == "superior" }
                val hasBottom = categories.any { it == "bottom" || it == "inferior" }
                val hasBase = categories.any { it == "base" || it == "vestido" }
                val hasFootwear = categories.any { it == "footwear" || it == "complementos" }
                
                if ((hasTop && hasBottom) || hasBase) {
                    sectorBonus += 8.0
                } else {
                    sectorBonus -= 15.0
                }
                if (hasFootwear) {
                    sectorBonus += 4.0
                }
                
                val totalScore = ((colorScore + styleScore + weatherScore) / 3.0 + sectorBonus).coerceIn(10.0, 100.0)
                
                val advice = when(tone.trim().lowercase()) {
                    "sarcastic" -> {
                        if (totalScore < 70.0) {
                            "Vaya, esa combinación en el lienzo es... valiente. Ojalá no salgas a la calle así."
                        } else {
                            "Sorprendentemente, este ensamble tiene coherencia. Supongo que los milagros ocurren."
                        }
                    }
                    "diva" -> {
                        if (totalScore < 70.0) {
                            "¡Por favor, no! Al lienzo le falta drama, accesorios dorados y presencia."
                        } else {
                            "¡Espectacular, cariño! Esta combinación en el tablero es puro estilo pasarela."
                        }
                    }
                    "nervous" -> {
                        if (totalScore < 70.0) {
                            "¿Estás seguro de esto? Siento que la combinación podría verse un poco extraña..."
                        } else {
                            "¡Se ve bastante bien! No deberíamos preocuparnos demasiado, ¡creo que combina!"
                        }
                    }
                    else -> {
                        if (totalScore < 70.0) {
                            "El contraste de piezas o adecuación climática podría mejorarse en el tablero."
                        } else {
                            "Una silueta equilibrada de múltiples prendas con tonos de alta armonía visual."
                        }
                    }
                }
                
                val responseBody = JSONObject().apply {
                    put("total_score", totalScore)
                    put("color_score", colorScore)
                    put("style_score", styleScore)
                    put("pattern_score", 85.0)
                    put("weather_score", weatherScore)
                    put("advice", advice)
                }
                
                return JSONObject().apply {
                    put("ok", true)
                    put("status", 200)
                    put("body", responseBody)
                }
            }

            val closetIdParam = uri.getQueryParameter("closet_id")
            val boutiqueIdParam = uri.getQueryParameter("boutique_id")

            if (closetIdParam != null && boutiqueIdParam != null) {
                val closetId = closetIdParam.toIntOrNull()
                val boutiqueId = boutiqueIdParam.toIntOrNull()
                if (closetId == null || boutiqueId == null) {
                    return JSONObject().apply {
                        put("ok", false)
                        put("status", 400)
                        put("body", "Invalid closet_id or boutique_id format")
                    }
                }
                val closetItem = activity.repository.getClotheById(closetId)
                val boutiqueItem = activity.repository.getClotheById(boutiqueId)
                if (closetItem == null || boutiqueItem == null) {
                    return JSONObject().apply {
                        put("ok", false)
                        put("status", 400)
                        put("body", "Closet or boutique item not found")
                    }
                }

                val cityIndex = uri.getQueryParameter("city_index")?.toIntOrNull() ?: 0
                val weather = activity.cities.getOrElse(cityIndex) { activity.cities[0] }
                val bodyShape = uri.getQueryParameter("body_shape") ?: "hourglass"
                val occasion = uri.getQueryParameter("occasion") ?: "Casual"
                val tone = uri.getQueryParameter("tone") ?: "classy"
                val emotion = uri.getQueryParameter("emotion") ?: "relaxed"

                // 1. Color Score (base 80.0)
                val c1 = closetItem.color.replace("#", "").trim().lowercase()
                val c2 = boutiqueItem.color.replace("#", "").trim().lowercase()
                val colorScore = if (c1 == c2) {
                    60.0
                } else if ((c1 == "121212" && c2 == "ffffff") || (c1 == "ffffff" && c2 == "121212")) {
                    98.0
                } else {
                    try {
                        if (c1.length == 6 && c2.length == 6) {
                            val r1 = c1.substring(0, 2).toInt(16)
                            val g1 = c1.substring(2, 4).toInt(16)
                            val b1 = c1.substring(4, 6).toInt(16)
                            val r2 = c2.substring(0, 2).toInt(16)
                            val g2 = c2.substring(2, 4).toInt(16)
                            val b2 = c2.substring(4, 6).toInt(16)
                            val dist = Math.sqrt(
                                Math.pow((r1 - r2).toDouble(), 2.0) +
                                Math.pow((g1 - g2).toDouble(), 2.0) +
                                Math.pow((b1 - b2).toDouble(), 2.0)
                            )
                            80.0 + (dist / 441.67) * 10.0
                        } else {
                            80.0
                        }
                    } catch (e: Exception) {
                        80.0
                    }
                }

                // 2. Style Score (base 75.0)
                val s1 = closetItem.style.trim().lowercase()
                val s2 = boutiqueItem.style.trim().lowercase()
                val styleScore = if (s1 == s2) {
                    95.0
                } else if ((s1 == "formal" && s2 == "casual") || (s1 == "casual" && s2 == "formal")) {
                    85.0
                } else {
                    75.0
                }

                // 3. Pattern/Textile Score (base 80.0)
                val mat1 = (closetItem.subcategory + " " + closetItem.name).lowercase()
                val mat2 = (boutiqueItem.subcategory + " " + boutiqueItem.name).lowercase()
                val isSilk1 = mat1.contains("seda") || mat1.contains("silk")
                val isWool1 = mat1.contains("lana") || mat1.contains("wool")
                val isLeather1 = mat1.contains("cuero") || mat1.contains("leather")
                val isSilk2 = mat2.contains("seda") || mat2.contains("silk")
                val isWool2 = mat2.contains("lana") || mat2.contains("wool")
                val isLeather2 = mat2.contains("cuero") || mat2.contains("leather")

                val patternScore = if ((isSilk1 && isWool2) || (isWool1 && isSilk2)) {
                    90.0
                } else if (isLeather1 && isLeather2) {
                    65.0
                } else {
                    80.0
                }

                // 4. Weather Score (base 85.0)
                var weatherScore = 85.0
                val temp = weather.tempCelsius
                if (temp < closetItem.minTemp || temp > closetItem.maxTemp ||
                    temp < boutiqueItem.minTemp || temp > boutiqueItem.maxTemp) {
                    weatherScore -= 20.0
                }
                if (weather.condition.lowercase().contains("lluvia") && (!closetItem.rainFriendly || !boutiqueItem.rainFriendly)) {
                    weatherScore -= 30.0
                }
                weatherScore = weatherScore.coerceIn(20.0, 100.0)

                // 5. Context / Occasion Adjustment
                var contextAdj = 0.0
                if (closetItem.style.trim().lowercase() == occasion.trim().lowercase() ||
                    boutiqueItem.style.trim().lowercase() == occasion.trim().lowercase()) {
                    contextAdj += 5.0
                }

                // 6. Emotion / Sentiment Adjustment
                var emotionAdj = 0.0
                if (emotion.trim().lowercase() == "confident") {
                    if (c1 == "121212" || c2 == "121212") {
                        emotionAdj += 3.0
                    }
                }
                if (emotion.trim().lowercase() == "energetic") {
                    val name1 = closetItem.colorName.lowercase()
                    val name2 = boutiqueItem.colorName.lowercase()
                    val col1 = closetItem.color.lowercase()
                    val col2 = boutiqueItem.color.lowercase()
                    val hasYellowOrRed1 = name1.contains("yellow") || name1.contains("red") || name1.contains("amarillo") || name1.contains("rojo") || col1.contains("red") || col1.contains("yellow")
                    val hasYellowOrRed2 = name2.contains("yellow") || name2.contains("red") || name2.contains("amarillo") || name2.contains("rojo") || col2.contains("red") || col2.contains("yellow")
                    if (hasYellowOrRed1 || hasYellowOrRed2) {
                        emotionAdj += 4.0
                    }
                }

                val totalScore = ((colorScore + styleScore + patternScore + weatherScore) / 4.0 + contextAdj + emotionAdj).coerceIn(10.0, 100.0)

                // Generate advice
                val advice = when(tone.trim().lowercase()) {
                    "sarcastic" -> {
                        if (totalScore < 70.0) {
                            "Vaya, esa combinación es... valiente. Ojalá no te encuentres con cámaras hoy."
                        } else {
                            "Sorprendentemente, esto calza bien. Supongo que los milagros ocurren."
                        }
                    }
                    "diva" -> {
                        if (totalScore < 70.0) {
                            "¡Por favor, no! Necesitamos drama, accesorios dorados y presencia."
                        } else {
                            "¡Espectacular, cariño! Vas a acaparar todas las miradas de la pasarela."
                        }
                    }
                    "nervous" -> {
                        "¿Estás seguro de esto? La policía de la moda podría estar vigilándonos..."
                    }
                    else -> {
                        "Una silueta equilibrada con tonos acordes a tu paleta estacional."
                    }
                }

                val responseBody = JSONObject().apply {
                    put("total_score", totalScore)
                    put("color_score", colorScore)
                    put("style_score", styleScore)
                    put("pattern_score", patternScore)
                    put("weather_score", weatherScore)
                    put("advice", advice)
                }

                return JSONObject().apply {
                    put("ok", true)
                    put("status", 200)
                    put("body", responseBody)
                }
            } else {
                val cityIndex = uri.getQueryParameter("city_index")?.toIntOrNull() ?: 0
                val weather = activity.cities.getOrElse(cityIndex) { activity.cities[0] }
                val userStyle = uri.getQueryParameter("style") ?: ""
                val userColorSeason = uri.getQueryParameter("color_season") ?: ""

                val clothes: List<ClotheItem> = activity.repository.getOwnedClothes()

                val tops = clothes.filter { item ->
                    val c = item.category.trim().lowercase()
                    c == "top" || c == "superior"
                }
                val bottoms = clothes.filter { item ->
                    val c = item.category.trim().lowercase()
                    c == "bottom" || c == "inferior"
                }
                val footwear = clothes.filter { item ->
                    val c = item.category.trim().lowercase()
                    c == "footwear" || c == "calzado" || c == "complementos" || c == "accessory"
                }
                val outerwear = clothes.filter { item ->
                    val c = item.category.trim().lowercase()
                    c == "outerwear" || c == "abrigo" || c == "base"
                }

                // Score each owned item
                val scoredClothes: List<Pair<ClotheItem, Double>> = clothes.map { item: ClotheItem ->
                    var score = 0.0
                    if (userStyle.isNotEmpty() && item.style.trim().lowercase() == userStyle.trim().lowercase()) {
                        score += 50.0
                    }
                    if (userColorSeason.isNotEmpty() && colorMatchesSeason(item.colorName, item.color, userColorSeason)) {
                        score += 30.0
                    }
                    Pair(item, score)
                }

                val recommendedTops = scoredClothes.filter { pair ->
                    val c = pair.first.category.trim().lowercase()
                    c == "top" || c == "superior"
                }.sortedByDescending { it.second }

                val recommendedBottoms = scoredClothes.filter { pair ->
                    val c = pair.first.category.trim().lowercase()
                    c == "bottom" || c == "inferior"
                }.sortedByDescending { it.second }

                val recommendedFootwear = scoredClothes.filter { pair ->
                    val c = pair.first.category.trim().lowercase()
                    c == "footwear" || c == "calzado" || c == "complementos" || c == "accessory"
                }.sortedByDescending { it.second }

                val recommendedOuterwear = scoredClothes.filter { pair ->
                    val c = pair.first.category.trim().lowercase()
                    c == "outerwear" || c == "abrigo" || c == "base"
                }.sortedByDescending { it.second }

                val top: ClotheItem? = recommendedTops.firstOrNull()?.first ?: tops.firstOrNull()
                val bottom: ClotheItem? = recommendedBottoms.firstOrNull()?.first ?: bottoms.firstOrNull()
                val shoes: ClotheItem? = recommendedFootwear.firstOrNull()?.first ?: footwear.firstOrNull()
                val outer: ClotheItem? = recommendedOuterwear.firstOrNull()?.first ?: outerwear.firstOrNull()

                val itemsArray = JSONArray()

                if (outer != null) {
                    itemsArray.put(JSONObject().apply {
                        put("type", "Abrigo")
                        put("name", outer.name)
                        put("part", "mannequin-abrigo")
                        put("why", "Un abrigo ideal seleccionado para tu paleta estacional y estilo.")
                        put("image", outer.imageUri)
                        put("badge", "Clima Fresco")
                    })
                }
                if (top != null) {
                    itemsArray.put(JSONObject().apply {
                        put("type", "Superior")
                        put("name", top.name)
                        put("part", "mannequin-superior")
                        put("why", "Aporta ligereza y estilo para el día templado de hoy.")
                        put("image", top.imageUri)
                        put("badge", "Esencial")
                    })
                }
                if (bottom != null) {
                    itemsArray.put(JSONObject().apply {
                        put("type", "Inferior")
                        put("name", bottom.name)
                        put("part", "mannequin-inferior")
                        put("why", "Pantalón cómodo que combina perfectamente con tu prenda superior.")
                        put("image", bottom.imageUri)
                        put("badge", "Conjuntado")
                    })
                }
                if (shoes != null) {
                    itemsArray.put(JSONObject().apply {
                        put("type", "Calzado")
                        put("name", shoes.name)
                        put("part", "mannequin-calzado")
                        put("why", "Calzado ideal para caminar seguro por la pasarela de la ciudad.")
                        put("image", shoes.imageUri)
                        put("badge", "Protección")
                    })
                }

                val response = JSONObject().apply {
                    put("items", itemsArray)
                }
                return JSONObject().apply {
                    put("ok", true)
                    put("status", 200)
                    put("body", response)
                }
            }
        }

        private fun handleScanClothe(body: String?): JSONObject {
            val activity = activityRef.get() ?: return JSONObject()
            val webView = webViewRef.get() ?: return JSONObject()

            var imgBase64: String? = null
            var fileName = ""

            try {
                if (!body.isNullOrBlank()) {
                    val json = JSONObject(body)
                    imgBase64 = json.optString("image_base64", json.optString("base64", json.optString("image", "")))
                    fileName = json.optString("filename", "")
                }
            } catch (e: Exception) {
                e.printStackTrace()
            }

            // 1. Try Gemini Multimodal Vision API if image base64 is available
            if (!imgBase64.isNullOrBlank()) {
                val geminiRes = callGeminiVisionApi(imgBase64)
                if (geminiRes != null) {
                    val catVal = geminiRes.optString("category", "calzado").lowercase()
                    val normalizedCat = when {
                        catVal.contains("sup") || catVal.contains("top") -> "superior"
                        catVal.contains("inf") || catVal.contains("bot") -> "inferior"
                        catVal.contains("abrig") || catVal.contains("out") || catVal.contains("chaq") -> "abrigo"
                        catVal.contains("calz") || catVal.contains("foot") || catVal.contains("zapat") -> "calzado"
                        catVal.contains("acc") -> "accesorio"
                        else -> "calzado"
                    }

                    val colorHex = geminiRes.optString("color_hex", "#008a96")
                    val colorNombre = geminiRes.optString("color_nombre", "Turquesa")

                    val scanResult = JSONObject().apply {
                        put("tipo", geminiRes.optString("tipo", "Prenda Escaneada"))
                        put("estilo", geminiRes.optString("estilo", "Casual"))
                        put("color_hex", colorHex)
                        put("color_nombre", colorNombre)
                        put("colores", JSONArray().apply { put(colorHex) })
                        put("temp_category", geminiRes.optString("temp_category", "Cálido (>= 22°C)"))
                        put("confianza", geminiRes.optInt("confianza", 96))
                        put("consejo", geminiRes.optString("consejo", "Combina excelente con tonos neutros."))
                        put("cat", normalizedCat)
                        put("category", normalizedCat)
                        put("material", geminiRes.optString("material", "Sintético / Goma"))
                    }

                    return JSONObject().apply {
                        put("ok", true)
                        put("status", 200)
                        put("body", scanResult)
                    }
                }
            }

            // 2. Fallback: Intelligent Local Bitmap HSV Pixel Color & Feature Analysis
            val localResult = analyzeBitmapLocally(imgBase64, fileName)
            return JSONObject().apply {
                put("ok", true)
                put("status", 200)
                put("body", localResult)
            }
        }

        private fun callGeminiVisionApi(base64Image: String): JSONObject? {
            try {
                val apiKey = BuildConfig.GEMINI_API_KEY
                if (apiKey.isEmpty() || apiKey == "your_api_key_here") return null

                val url = java.net.URL("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=$apiKey")
                val conn = url.openConnection() as java.net.HttpURLConnection
                conn.requestMethod = "POST"
                conn.setRequestProperty("Content-Type", "application/json")
                conn.connectTimeout = 7000
                conn.readTimeout = 10000
                conn.doOutput = true

                val promptText = """Analyze this clothing, shoe, or fashion accessory image. Return ONLY a single valid JSON object with no markdown formatting or extra text, using these exact keys:
{
  "tipo": "Precise name in Spanish (e.g. Chanclas, Zuecos, Tenis, Botas, Camiseta, Blusa, Jeans, Pantalón, Blazer, Chaqueta, Abrigo, Bolso, Gafas de Sol)",
  "category": "superior | inferior | calzado | abrigo | accesorio",
  "estilo": "Casual | Deportivo | Streetwear | Formal | Elegante | Minimalista",
  "material": "Sintético / Goma | Algodón | Seda | Cuero | Lana | Lino | Mezclilla",
  "color_hex": "#HEX code of primary color (e.g. #008a96 or #121212)",
  "color_nombre": "Accurate Spanish color name (e.g. Turquesa, Azul Verdoso, Azul Marino, Verde Oliva, Negro, Blanco, Rojo, Café, Gris)",
  "temp_category": "Cálido (>= 22°C) | Templado (16°C - 21°C) | Frío (<= 15°C)",
  "consejo": "A 1-sentence styling recommendation in Spanish",
  "confianza": 96
}"""

                val cleanBase64 = if (base64Image.contains(",")) base64Image.substringAfter(",") else base64Image

                val jsonReq = JSONObject().apply {
                    put("contents", JSONArray().apply {
                        put(JSONObject().apply {
                            put("parts", JSONArray().apply {
                                put(JSONObject().apply { put("text", promptText) })
                                put(JSONObject().apply {
                                    put("inlineData", JSONObject().apply {
                                        put("mimeType", "image/jpeg")
                                        put("data", cleanBase64)
                                    })
                                })
                            })
                        })
                    })
                }

                conn.outputStream.use { os ->
                    os.write(jsonReq.toString().toByteArray(Charsets.UTF_8))
                }

                if (conn.responseCode == 200) {
                    val respText = conn.inputStream.bufferedReader().use { it.readText() }
                    val respJson = JSONObject(respText)
                    val candidates = respJson.optJSONArray("candidates")
                    if (candidates != null && candidates.length() > 0) {
                        val candidate = candidates.getJSONObject(0)
                        val content = candidate.optJSONObject("content")
                        val parts = content?.optJSONArray("parts")
                        if (parts != null && parts.length() > 0) {
                            var rawText = parts.getJSONObject(0).optString("text", "").trim()
                            if (rawText.startsWith("```json")) {
                                rawText = rawText.removePrefix("```json").removeSuffix("```").trim()
                            } else if (rawText.startsWith("```")) {
                                rawText = rawText.removePrefix("```").removeSuffix("```").trim()
                            }
                            return JSONObject(rawText)
                        }
                    }
                }
            } catch (e: Exception) {
                e.printStackTrace()
            }
            return null
        }

        private fun analyzeBitmapLocally(base64Image: String?, filename: String): JSONObject {
            var hexColor = "#008a96"
            var colorName = "Turquesa"
            var category = "calzado"
            var tipo = "Chanclas / Zuecos"
            var material = "Sintético / Goma"
            var estilo = "Casual"

            if (!base64Image.isNullOrBlank()) {
                try {
                    val cleanBase64 = if (base64Image.contains(",")) base64Image.substringAfter(",") else base64Image
                    val bytes = android.util.Base64.decode(cleanBase64, android.util.Base64.DEFAULT)
                    val bitmap = android.graphics.BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
                    if (bitmap != null) {
                        val width = bitmap.width
                        val height = bitmap.height

                        // Sample central region (15%-85% width, 15%-85% height) to extract object pixels
                        var rSum = 0L; var gSum = 0L; var bSum = 0L; var pixelCount = 0

                        val startX = (width * 0.15).toInt().coerceAtLeast(0)
                        val endX = (width * 0.85).toInt().coerceAtMost(width)
                        val startY = (height * 0.15).toInt().coerceAtLeast(0)
                        val endY = (height * 0.85).toInt().coerceAtMost(height)

                        val step = 4
                        for (x in startX until endX step step) {
                            for (y in startY until endY step step) {
                                val pixel = bitmap.getPixel(x, y)
                                val r = (pixel shr 16) and 0xFF
                                val g = (pixel shr 8) and 0xFF
                                val b = pixel and 0xFF

                                // Ignore background (tiles/bright floor > 220 or dark shadows < 20 unless all pixels dark)
                                val isWhiteTile = r > 215 && g > 215 && b > 215
                                val isShadow = r < 20 && g < 20 && b < 20
                                if (!isWhiteTile && !isShadow) {
                                    rSum += r
                                    gSum += g
                                    bSum += b
                                    pixelCount++
                                }
                            }
                        }

                        if (pixelCount > 0) {
                            val avgR = (rSum / pixelCount).toInt()
                            val avgG = (gSum / pixelCount).toInt()
                            val avgB = (bSum / pixelCount).toInt()

                            hexColor = String.format("#%02X%02X%02X", avgR, avgG, avgB)

                            // Convert to HSV for accurate Spanish color naming
                            val hsv = FloatArray(3)
                            android.graphics.Color.RGBToHSV(avgR, avgG, avgB, hsv)
                            val hue = hsv[0]
                            val sat = hsv[1]
                            val valPercent = hsv[2]

                            colorName = when {
                                sat < 0.12f && valPercent > 0.82f -> "Blanco"
                                sat < 0.12f && valPercent < 0.22f -> "Negro"
                                sat < 0.12f -> "Gris"
                                hue in 160f..205f -> "Turquesa / Azul Verdoso"
                                hue in 205f..250f -> if (valPercent < 0.4f) "Azul Marino" else "Azul Celeste"
                                hue in 80f..160f -> if (valPercent < 0.5f) "Verde Oliva" else "Verde Esmeralda"
                                hue in 0f..15f || hue in 345f..360f -> "Rojo"
                                hue in 15f..45f -> if (valPercent < 0.5f) "Marrón / Café" else "Naranja"
                                hue in 45f..80f -> "Amarillo / Beige"
                                hue in 270f..345f -> "Rosa / Morado"
                                else -> "Azul"
                            }
                        }

                        // Inspect Filename Heuristics & Aspect Ratio for Category
                        val lowFname = filename.lowercase()
                        val aspect = width.toFloat() / height.toFloat()

                        if (lowFname.contains("pant") || lowFname.contains("jean") || lowFname.contains("short") || lowFname.contains("falda")) {
                            category = "inferior"
                            tipo = if (lowFname.contains("falda")) "Falda" else if (lowFname.contains("jean")) "Jeans" else "Pantalón"
                            material = "Mezclilla / Algodón"
                        } else if (lowFname.contains("shoe") || lowFname.contains("zapa") || lowFname.contains("bota") || lowFname.contains("tenis") || lowFname.contains("croc") || lowFname.contains("chancla")) {
                            category = "calzado"
                            tipo = if (lowFname.contains("chancla") || lowFname.contains("croc")) "Chanclas / Zuecos" else if (lowFname.contains("bota")) "Botas" else "Tenis"
                            material = "Sintético / Goma"
                        } else if (lowFname.contains("abrigo") || lowFname.contains("chaq") || lowFname.contains("blazer") || lowFname.contains("jacket")) {
                            category = "abrigo"
                            tipo = "Chaqueta / Abrigo"
                            material = "Lana / Poliéster"
                        } else if (lowFname.contains("bag") || lowFname.contains("bols") || lowFname.contains("gaf")) {
                            category = "accesorio"
                            tipo = "Bolso / Accesorio"
                            material = "Cuero / Sintético"
                        } else if (aspect > 1.15f) {
                            category = "calzado"
                            tipo = "Chanclas / Zuecos / Tenis"
                            material = "Sintético / Goma"
                        } else if (aspect < 0.72f) {
                            category = "inferior"
                            tipo = "Pantalón / Jeans"
                            material = "Mezclilla / Algodón"
                        } else {
                            category = "superior"
                            tipo = "Camiseta / Blusa"
                            material = "Algodón"
                        }
                    }
                } catch (e: Exception) {
                    e.printStackTrace()
                }
            }

            return JSONObject().apply {
                put("tipo", tipo)
                put("estilo", estilo)
                put("color_hex", hexColor)
                put("color_nombre", colorName)
                put("colores", JSONArray().apply { put(hexColor) })
                put("temp_category", "Cálido (>= 22°C)")
                put("confianza", 92)
                put("consejo", "Análisis de visión completado. Ideal para outfits casuales y urbanos.")
                put("cat", category)
                put("category", category)
                put("material", material)
            }
        }

        private fun ClotheItem.toJsJson(): JSONObject {
            val activity = activityRef.get() ?: return JSONObject()
            val webView = webViewRef.get() ?: return JSONObject()
            return JSONObject().apply {
                put("id", id)
                put("name", name)
                put("category", category)
                put("subcategory", subcategory)
                put("color", color)
                put("colorName", colorName)
                put("size", size)
                put("style", style)
                put("pattern", style)
                put("imageUri", imageUri)
                put("image_url", imageUri)
                put("isPurchased", isPurchased)
                put("price", price)
                put("store_name", storeName)
                put("storeName", storeName)
                put("storeUrl", storeUrl)
                put("minTemp", minTemp)
                put("maxTemp", maxTemp)
                put("rainFriendly", rainFriendly)
            }
        }
    }
}
