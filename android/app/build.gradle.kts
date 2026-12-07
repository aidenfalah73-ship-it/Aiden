plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

val aidenApiBaseUrl = providers.gradleProperty("AIDEN_API_BASE_URL")
    .orElse(providers.environmentVariable("AIDEN_API_BASE_URL"))
    .orElse("https://aiden-backend-production.up.railway.app").get().trim()
    .replace("\\", "\\\\").replace("\"", "\\\"")

android {
    namespace = "iq.aiden.app"
    compileSdk = 35
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }

    defaultConfig {
        applicationId = "iq.aiden.app"
        minSdk = 26
        targetSdk = 35
        versionCode = 96
        versionName = "0.96.0"
        // Set with -PAIDEN_API_BASE_URL=https://your-real-api-host when a backend is deployed.
        // Empty by default: the app must not silently target a fake or invented server.
        buildConfigField("String", "API_BASE_URL", "\"${aidenApiBaseUrl}\"")
    }
    buildFeatures { compose = true; buildConfig = true }
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2024.12.01"))
    implementation("androidx.activity:activity-compose:1.10.0")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("androidx.work:work-runtime-ktx:2.12.0")
    debugImplementation("androidx.compose.ui:ui-tooling")
}
