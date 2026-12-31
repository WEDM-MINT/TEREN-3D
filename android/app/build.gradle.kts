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
        versionCode = 2
        versionName = "1.1"
        manifestPlaceholders["nazwa"] = "Teren 3D"
    }
    // Wersja próbna (#9) stoi obok zwykłej: ta jest podpisana jednorazowym kluczem, więc nie da się jej podmienić bez usuwania.
    buildTypes { getByName("debug") { applicationIdSuffix = ".obiekty"; versionNameSuffix = "-obiekty"; manifestPlaceholders["nazwa"] = "Teren 3D obiekty" } }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    // Pliki Potree w assets sa juz spakowane/binarne - nie kompresuj (szybszy start).
    androidResources { noCompress += listOf("js", "bin", "wasm", "json", "png", "css", "html") }
}
