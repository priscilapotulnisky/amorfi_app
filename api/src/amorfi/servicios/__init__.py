"""Servicios: los casos de uso y las reglas del negocio.

Usan los repositorios para leer y guardar datos. Nunca hablan con HTTP ni con la base
directamente. Las reglas de cálculo (precios, promos) van como funciones puras,
sin base de datos, para poder probarlas solas.
"""
