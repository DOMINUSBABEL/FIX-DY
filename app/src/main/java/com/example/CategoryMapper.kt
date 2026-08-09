package com.example

object CategoryMapper {
    fun mapCategory(categoryRaw: String?): String {
        if (categoryRaw == null) return "Superior"
        val trimmedCategory = categoryRaw.trim().lowercase()
        return when (trimmedCategory) {
            "superior", "top", "camisas", "camisetas", "blusas" -> "Superior"
            "inferior", "bottom", "pantalones", "jeans", "faldas" -> "Inferior"
            "base", "dress", "vestido", "outerwear", "abrigo", "chaqueta", "blazer" -> "Abrigo"
            "calzado", "footwear", "shoes", "zapatos", "botas", "tenis", "chanclas", "zuecos", "sandalias" -> "Calzado"
            "complementos", "accessory", "accesorio", "bolsos", "gafas" -> "Accesorio"
            else -> categoryRaw.replaceFirstChar { it.uppercase() }
        }
    }
}

