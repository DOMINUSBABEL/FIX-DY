package com.example

import org.junit.Assert.assertEquals
import org.junit.Test

class CategoryMapperTest {

    @Test
    fun testOuterwearAndAbrigoMapToBase() {
        assertEquals("Base", CategoryMapper.mapCategory("outerwear"))
        assertEquals("Base", CategoryMapper.mapCategory("abrigo"))
        assertEquals("Base", CategoryMapper.mapCategory("vestido"))
        assertEquals("Base", CategoryMapper.mapCategory("base"))
    }

    @Test
    fun testTopAndSuperiorMapToSuperior() {
        assertEquals("Superior", CategoryMapper.mapCategory("top"))
        assertEquals("Superior", CategoryMapper.mapCategory("superior"))
    }

    @Test
    fun testBottomAndInferiorMapToInferior() {
        assertEquals("Inferior", CategoryMapper.mapCategory("bottom"))
        assertEquals("Inferior", CategoryMapper.mapCategory("inferior"))
    }

    @Test
    fun testAccessoriesAndFootwearMapToComplementos() {
        assertEquals("Complementos", CategoryMapper.mapCategory("accessory"))
        assertEquals("Complementos", CategoryMapper.mapCategory("accesorio"))
        assertEquals("Complementos", CategoryMapper.mapCategory("calzado"))
        assertEquals("Complementos", CategoryMapper.mapCategory("footwear"))
    }

    @Test
    fun testNullAndUnknownMapToSuperior() {
        assertEquals("Superior", CategoryMapper.mapCategory(null))
        assertEquals("Superior", CategoryMapper.mapCategory("unknown_category"))
    }
}
