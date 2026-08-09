package com.example

object CategoryMapper {
    fun mapCategory(categoryRaw: String?): String {
        if (categoryRaw == null) return "Superior"
        val trimmedCategory = categoryRaw.trim().lowercase()
        return when (trimmedCategory) {
            "superior", "top" -> "Superior"
            "inferior", "bottom" -> "Inferior"
            "base", "dress", "vestido", "outerwear", "abrigo" -> "Base"
            "complementos", "calzado", "footwear", "shoes", "accessory", "accesorio" -> "Complementos"
            else -> "Superior"
        }
    }
}
