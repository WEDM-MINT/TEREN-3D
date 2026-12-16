plugins {
    id("com.android.application")
}

android {
    namespace = "pl.wedm.teren3d"
    compileSdk = 35
    defaultConfig {
        applicationId = "pl.wedm.teren3d"
        minSdk = 30
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    // Pliki Potree w assets sa juz spakowane/binarne - nie kompresuj (szybszy start).
    androidResources { noCompress += listOf("js", "bin", "wasm", "json", "png", "css", "html") }
}
