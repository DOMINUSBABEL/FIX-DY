# Dressyourself 👗✨
### Tu Vestuario Inteligente y Asistente de Moda de Siguiente Generación

**Dressyourself** es un aplicativo móvil moderno para Android desarrollado nativamente utilizando **Jetpack Compose** y **Kotlin**. El sistema permite organizar tu colección personal de ropa, escanear prendas usando machine learning de visión de dispositivo en tiempo real, coordinar atuendos en función del clima, descubrir boutiques locales, rastrear pedidos de compras simuladas y compartir tus combinaciones preferidas en un feed social dinámico.

---

## 🚀 Características Clave del Aplicativo

### 1. 👚 Gestión Inteligente del Armario (Armario Termo-Climático)
- Registra tus prendas organizadas en categorías: prendas superiores (Tops), inferiores (Bottoms), abrigos (Outerwear), calzado (Footwear) y accesorios.
- Filtra tus prendas por categoría y estilo para mantener una visión nítida.
- Integra un **sistema de escaneo de visión ML con algoritmos on-device**. Al importar una foto, el algoritmo analiza en tiempo real la silueta, contornos de tela, patrones e histogramas de color HSV para sugerir etiquetas, tallas sugeridas, estilo y el rango de temperatura óptimo de confort sin necesidad de conexión a internet o APIs en la nube.

### 2. 🌤️ Recomendación Diaria en base al Clima (Asistente de Outfits)
- Integra una simulación realista de **geolocalización en tiempo real** GPS.
- Determina las temperaturas mínimas y máximas de confort y si una prenda es resistente al agua.
- Configura un recomendador que coordina una combinación completa (Top + Bottom + Footwear + Abrigo) basada en factores meteorológicos en tiempo real (temperatura actual, ráfagas de viento, nivel de humedad y lluvia) y la ocasión del día elegida (Casual, Formal, Deportivo, Fiesta).
- Permite registrar nombres personalizados para tus conjuntos favoritos y exportarlos en un solo toque.

### 3. 🛍️ Perchero y Tiendas Locales Integradas (Boutique)
- Dispone tus prendas nativas al lado de artículos de tiendas de moda famosas locales.
- **Etiquetas de Compra Clara**: Los artículos de tiendas locales siempre muestran una etiqueta visible de **"Aún no está comprada"** para diferenciarlas de tus conjuntos disponibles.
- **Probador de Coordinación (Fitting Screen)**: Permite previsualizar cómo se complementa una prenda en venta de Zara o H&M de forma adyacente con la ropa que de verdad posees para evaluar la compatibilidad de estilos.
- **Navegador Web Integrado**: Accede a portales globales auténticos como **Zara, H&M, Mango, Decathlon y Pull&Bear** nativamente sin salir del aplicativo utilizando nuestro WebView optimizado.
- Rastrear pedidos en tiempo real con una barra de progreso dinámico que avanza autónomamente mostrando la transición del estado de tus despachos.

### 4. 🌟 Feed Social y Ranking
- Comparte tus outfits favoritos guardados de tu closet personal.
- Visualiza looks compartidos por las demás diseñadoras de la comunidad.
- Sistema de votaciones y likes en tiempo real que reordena y destaca los mejores conjuntos.

### 5. 🔔 Bandeja de Notificaciones y Recomendaciones Diarias
- Recibe recordatorios periódicos automáticos sobre alertas de mal clima (ej: "Se pronostica lluvia y caída de temperatura hoy. Te sugerimos portar tu campera impermeable azul y tus zapatillas oscuras").

---

## 🛠️ Tecnologías Utilizadas

- **Lenguaje**: Kotlin nativo de alta fidelidad.
- **UI Framework**: Jetpack Compose (Material Design 3 moderno).
- **Base de Datos**: Jetpack Room Persistence Library para el guardado local del closet, combinaciones y pedidos.
- **Multi-Hilo**: Kotlin Coroutines y Flow para actualizaciones reactivas asíncronas en tiempo real.
- **Carga de Imágenes**: Coil Compose CDN imagen loader.
- **Arquitectura**: MVVM (Model-View-ViewModel) con patrón de diseño Repository de excelente granularidad.

---

## 📋 Guía de Instalación y Configuración

Sigue estos pasos sencillos para compilar y ejecutar **Dressyourself** en tu entorno:

### Requisitos Previos
1. **Android Studio** (versión Ladybug o posterior recomendada).
2. **Java Development Kit (JDK) 11 o 17** instalado y configurado.
3. El SDK de Android para el nivel de API 34 o posterior.

### Pasos
1. **Clona el Repositorio**:
   ```bash
   git clone https://github.com/DOMINUSBABEL/Dressyourself.git
   ```
2. **Abre el Proyecto**:
   - Inicia Android Studio, haz clic en **File > Open**, y selecciona la carpeta raíz del proyecto clonado.
3. **Sincronización de Gradle**:
   - Android Studio detectará los archivos de configuración asíncronos en Kotlin DSL (`build.gradle.kts`). Espera a que la descarga de dependencias y la indexación inicial de `libs.versions.toml` finalicen exitosamente.
4. **Ejecución en Emulador/Dispositivo**:
   - Conecta un dispositivo físico con Depuración USB activa o inicia un Dispositivo Virtual Android (AVD) desde el Device Manager.
   - Haz clic en **Run (botón de play verde)** en la barra superior. Android Studio compilará el APK de debug y lo instalará de forma fluida.

---

## ⚙️ Configuración Óptima
- El aplicativo ya incluye **imágenes de muestra de alta definición basadas en Unsplash** pre-cargadas en un callback inicial de Room para que no inicie vacío y puedas experimentar de inmediato sus capacidades visuales.
- No requiere claves de API pesadas para propósitos locales por defecto, lo que maximiza la privacidad, optimiza el consumo de batería del dispositivo móvil y garantiza un funcionamiento offline sumamente veloz.

Desarrollado con especial atención en los detalles de navegación, consistencia tipográfica, insets para cámaras con notch y estándares de accesibilidad Material 3.
