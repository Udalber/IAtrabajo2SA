"""
test_casos.py - Pruebas unitarias y casos de prueba del sistema
Valida funcionalidad de todos los módulos
"""

import sys
from datetime import datetime

from datos_bogota import (
    obtener_parada, obtener_ruta, obtener_obras_activas, 
    obtener_rutas_alternativas
)
from utils import (
    distancia_euclidiana, hora_a_minutos, minutos_a_hora,
    es_hora_pico, calcular_ocupacion_dinamica
)
from funciones_objetivo import (
    calcular_Z, calcular_penalizacion_tiempo, calidad_solucion
)
from restricciones import (
    validar_maximo_transbordo, validar_llegar_antes_8am,
    es_solucion_factible
)
from reglas_logicas import BaseConocimiento
from sa_algoritmo import SimulatedAnnealing


class Pruebas:
    """Suite de pruebas para el sistema."""
    
    def __init__(self):
        self.resultados = []
        self.total_pruebas = 0
        self.pruebas_pasadas = 0
        self.pruebas_fallidas = 0
    
    def registrar_prueba(self, nombre: str, resultado: bool, detalles: str = ""):
        """Registra el resultado de una prueba."""
        self.total_pruebas += 1
        
        if resultado:
            self.pruebas_pasadas += 1
            estado = "[PASO]"
        else:
            self.pruebas_fallidas += 1
            estado = "[FALLO]"
        
        self.resultados.append({
            'nombre': nombre,
            'estado': estado,
            'detalles': detalles,
        })
        
        print(f"{estado} - {nombre}")
        if detalles:
            print(f"    Detalles: {detalles}")
    
    # ===== PRUEBAS DE DATOS =====
    
    def prueba_1_datos_paradas(self):
        """Prueba 1: Verificar paradas"""
        parada = obtener_parada(1)
        resultado = parada is not None and parada['id'] == 1 and parada['nombre'] == 'Suba'
        self.registrar_prueba(
            "Datos: Parada válida (Suba)",
            resultado,
            f"Parada obtenida: {parada['nombre'] if parada else 'None'}"
        )
    
    def prueba_2_datos_rutas(self):
        """Prueba 2: Verificar rutas"""
        ruta = obtener_ruta(101)
        resultado = ruta is not None and ruta['id'] == 101
        self.registrar_prueba(
            "Datos: Ruta válida (101)",
            resultado,
            f"Ruta tipo: {ruta.get('tipo', 'N/A') if ruta else 'None'}"
        )
    
    def prueba_3_obras_activas(self):
        """Prueba 3: Verificar obras vigentes"""
        obras = obtener_obras_activas('2026-03-30')
        resultado = len(obras) >= 3
        self.registrar_prueba(
            "Datos: Obras activas en 2026-03-30",
            resultado,
            f"Total obras: {len(obras)}"
        )
    
    # ===== PRUEBAS DE UTILIDADES =====
    
    def prueba_4_distancia_euclidiana(self):
        """Prueba 4: Cálculo de distancia"""
        # Coordenadas aproximadas Suba -> Centro (Haversine da ~15.4 km)
        dist = distancia_euclidiana(4.8581, -74.0397, 4.7200, -74.0550)
        resultado = 10 <= dist <= 18
        self.registrar_prueba(
            "Utils: Distancia Euclidiana",
            resultado,
            f"Distancia calculada: {dist:.2f} km"
        )
    
    def prueba_5_conversiones_hora(self):
        """Prueba 5: Conversiones de hora"""
        minutos = hora_a_minutos('06:45')
        hora_nueva = minutos_a_hora(minutos + 35)
        resultado = minutos == 405 and hora_nueva == '07:20'
        self.registrar_prueba(
            "Utils: Conversiones de hora",
            resultado,
            f"06:45 -> {minutos}min -> +35min -> {hora_nueva}"
        )
    
    def prueba_6_hora_pico(self):
        """Prueba 6: Detección de hora pico"""
        es_pico_6_45 = es_hora_pico('06:45')
        es_pico_10_00 = es_hora_pico('10:00')
        resultado = es_pico_6_45 and not es_pico_10_00
        self.registrar_prueba(
            "Utils: Hora pico [06:00-08:00]",
            resultado,
            f"06:45 es pico: {es_pico_6_45}, 10:00 es pico: {es_pico_10_00}"
        )
    
    def prueba_7_ocupacion_dinamica(self):
        """Prueba 7: Ocupación dinámica"""
        ocupacion_normal = calcular_ocupacion_dinamica(0.7, '10:00')
        ocupacion_pico = calcular_ocupacion_dinamica(0.7, '07:00')
        resultado = ocupacion_normal == 0.7 and ocupacion_pico > 0.7
        self.registrar_prueba(
            "Utils: Ocupación dinámica",
            resultado,
            f"Normal: {ocupacion_normal:.2f}, Pico: {ocupacion_pico:.2f}"
        )
    
    # ===== PRUEBAS DE FUNCIÓN OBJETIVO =====
    
    def prueba_8_función_objetivo_Z(self):
        """Prueba 8: Cálculo de Z"""
        from datos_bogota import TARIFA_PASAJE_INTEGRADO_2026_COP
        costo_ej = 2 * TARIFA_PASAJE_INTEGRADO_2026_COP
        solucion = {
            'distancia_total_km': 10,
            'costo_total': costo_ej,
            'hora_llegada': '07:20',
            'rutas_secuencia': [],
        }
        Z = calcular_Z(solucion)
        esperado = 0.4 * 10 + 0.4 * costo_ej + 0.2 * 0
        resultado = abs(Z - esperado) < 0.1
        self.registrar_prueba(
            "FuncObjetivo: Cálculo de Z",
            resultado,
            f"Z calculada: {Z:.2f}, esperada: {esperado:.2f}"
        )
    
    def prueba_9_penalizacion_tiempo(self):
        """Prueba 9: Penalización por tiempo"""
        pen_a_tiempo = calcular_penalizacion_tiempo('08:00')
        pen_tarde = calcular_penalizacion_tiempo('08:30')
        resultado = pen_a_tiempo == 0 and pen_tarde > 0
        self.registrar_prueba(
            "FuncObjetivo: Penalización tiempo",
            resultado,
            f"A tiempo (08:00): {pen_a_tiempo}, 30 min tarde: {pen_tarde}"
        )
    
    # ===== PRUEBAS DE RESTRICCIONES =====
    
    def prueba_10_maximo_transbordo(self):
        """Prueba 10: Restricción transbordo"""
        sol_0 = {'num_transbordes': 0}
        sol_1 = {'num_transbordes': 1}
        sol_2 = {'num_transbordes': 2}
        
        cumple_0, _ = validar_maximo_transbordo(sol_0)
        cumple_1, _ = validar_maximo_transbordo(sol_1)
        cumple_2, _ = validar_maximo_transbordo(sol_2)
        
        resultado = cumple_0 and cumple_1 and not cumple_2
        self.registrar_prueba(
            "Restricciones: Máximo 1 transbordo",
            resultado,
            f"0 transbordes: {cumple_0}, 1: {cumple_1}, 2: {cumple_2}"
        )
    
    def prueba_11_hora_limite_8am(self):
        """Prueba 11: Restricción hora 8am"""
        sol_antes = {'hora_llegada': '07:45'}
        sol_exacta = {'hora_llegada': '08:00'}
        sol_despues = {'hora_llegada': '08:15'}
        
        cumple_antes, _ = validar_llegar_antes_8am(sol_antes)
        cumple_exacta, _ = validar_llegar_antes_8am(sol_exacta)
        cumple_despues, _ = validar_llegar_antes_8am(sol_despues)
        
        resultado = cumple_antes and cumple_exacta and not cumple_despues
        self.registrar_prueba(
            "Restricciones: Llegar antes 08:00",
            resultado,
            f"07:45: {cumple_antes}, 08:00: {cumple_exacta}, 08:15: {cumple_despues}"
        )
    
    # ===== PRUEBAS DE REGLAS =====
    
    def prueba_12_regla_obras(self):
        """Prueba 12: Regla 1 - Descartar por obras"""
        bc = BaseConocimiento()
        
        rutas_test = [
            {'id': 101, 'tipo': 'SITP_zonal'},
            {'id': 'TM-K', 'tipo': 'TransMilenio'},
        ]
        
        rutas_validas = bc.regla_1_descartar_por_obras(rutas_test, '2026-03-30')
        
        # TM-K está bloqueada por Séptima
        resultado = len(rutas_validas) < len(rutas_test)
        self.registrar_prueba(
            "Reglas: Descartar por obras",
            resultado,
            f"Rutas originales: {len(rutas_test)}, válidas: {len(rutas_validas)}"
        )
    
    def prueba_13_regla_transbordo_pico(self):
        """Prueba 13: Regla 6 - Aumentar tiempo transbordo"""
        bc = BaseConocimiento()
        
        sol = {'num_transbordes': 1}
        tiempo_normal = bc.regla_6_aumentar_tiempo_transbordo_pico(sol, '10:00')
        tiempo_pico = bc.regla_6_aumentar_tiempo_transbordo_pico(sol, '07:00')
        
        resultado = tiempo_normal == 10.0 and tiempo_pico == 17.0
        self.registrar_prueba(
            "Reglas: Aumentar tiempo transbordo en pico",
            resultado,
            f"Normal (10:00): {tiempo_normal}, Pico (07:00): {tiempo_pico}"
        )
    
    # ===== PRUEBAS INTEGRALES =====
    
    def prueba_14_solucion_factible(self):
        """Prueba 14: Validación integral de factibilidad"""
        # Rutas no bloqueadas por obras el 2026-03-30 (TM-K y 102 sí lo están).
        # Ocupacion <= 0.8 en hora pico para cumplir R3 sin violación blanda extra.
        solucion = {
            'punto_A': 1,
            'punto_B': 6,
            'hora_llegada': '07:20',
            'num_transbordes': 1,
            'rutas_secuencia': [
                {'id': 101, 'ocupacion': 0.6},
                {'id': 'TM-A', 'ocupacion': 0.75},
            ],
        }
        
        es_factible, reporte = es_solucion_factible(
            solucion, {}, '2026-03-30', '06:45'
        )
        
        self.registrar_prueba(
            "Integral: Solución factible",
            es_factible,
            f"Violaciones: {len(reporte['violaciones'])}"
        )
    
    def prueba_15_simulated_annealing(self):
        """Prueba 15: Ejecución básica de SA"""
        params = {
            'T_inicial': 50.0,
            'T_minima': 0.1,
            'alpha': 0.95,
            'iteraciones_por_temp': 10,  # Pocas para test rápido
            'seed': 42,
        }
        
        sa = SimulatedAnnealing(params)
        
        try:
            resultado = sa.resolver(
                punto_A=1,
                punto_B=6,
                fecha='2026-03-30',
                hora_salida='06:45',
                verbose=False
            )
            
            mejor_sol = resultado['mejor_solucion']
            z_mejor = mejor_sol.get('Z', float('inf'))
            iteraciones = resultado['iteraciones']
            
            resultado_ok = (z_mejor < float('inf') and iteraciones > 0)
            
            self.registrar_prueba(
                "Integral: Simulated Annealing",
                resultado_ok,
                f"Z: {z_mejor:.2f}, Iteraciones: {iteraciones}"
            )
        
        except Exception as e:
            self.registrar_prueba(
                "Integral: Simulated Annealing",
                False,
                f"Excepción: {str(e)}"
            )
    
    # ===== EJECUCIÓN =====
    
    def ejecutar_todas(self):
        """Ejecuta todas las pruebas."""
        print("\n" + "="*70)
        print("SUITE DE PRUEBAS - SISTEMA DE ENRUTAMIENTO")
        print("="*70 + "\n")
        
        # Pruebas de datos
        print("PRUEBAS DE DATOS:")
        self.prueba_1_datos_paradas()
        self.prueba_2_datos_rutas()
        self.prueba_3_obras_activas()
        
        print("\nPRUEBAS DE UTILIDADES:")
        self.prueba_4_distancia_euclidiana()
        self.prueba_5_conversiones_hora()
        self.prueba_6_hora_pico()
        self.prueba_7_ocupacion_dinamica()
        
        print("\nPRUEBAS DE FUNCIÓN OBJETIVO:")
        self.prueba_8_función_objetivo_Z()
        self.prueba_9_penalizacion_tiempo()
        
        print("\nPRUEBAS DE RESTRICCIONES:")
        self.prueba_10_maximo_transbordo()
        self.prueba_11_hora_limite_8am()
        
        print("\nPRUEBAS DE REGLAS:")
        self.prueba_12_regla_obras()
        self.prueba_13_regla_transbordo_pico()
        
        print("\nPRUEBAS INTEGRALES:")
        self.prueba_14_solucion_factible()
        self.prueba_15_simulated_annealing()
        
        # Resumen
        print("\n" + "="*70)
        print("RESUMEN DE PRUEBAS")
        print("="*70)
        print(f"Total de pruebas: {self.total_pruebas}")
        print(f"Pasadas: {self.pruebas_pasadas} ({100*self.pruebas_pasadas/self.total_pruebas:.1f}%)")
        print(f"Fallidas: {self.pruebas_fallidas}")
        
        if self.pruebas_fallidas == 0:
            print("\n[EXITO] TODAS LAS PRUEBAS PASARON")
        else:
            print(f"\n[ERROR] {self.pruebas_fallidas} PRUEBAS FALLARON")
        
        print("="*70 + "\n")
        
        return self.pruebas_fallidas == 0


if __name__ == '__main__':
    pruebas = Pruebas()
    exito = pruebas.ejecutar_todas()
    
    sys.exit(0 if exito else 1)
