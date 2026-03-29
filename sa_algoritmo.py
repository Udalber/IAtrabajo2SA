import random
import math
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime

from datos_bogota import (
    obtener_parada,
    obtener_ruta,
    obtener_todas_rutas,
    obtener_rutas_conectan,
    PARADAS,
    RUTAS,
    TARIFA_PASAJE_INTEGRADO_2026_COP,
)
from utils import (
    distancia_euclidiana, tiempo_viaje, sumar_minutos_a_hora,
    hora_a_minutos, es_hora_pico, calcular_ocupacion_dinamica
)
from funciones_objetivo import calcular_Z, calcular_distancia_total, calcular_tiempo_total
from restricciones import es_solucion_factible
from reglas_logicas import BaseConocimiento


class SimulatedAnnealing:
    """
    Solver de enrutamiento usando Simulated Annealing.
    Encuentra ruta óptima de A a B minimizando Z.
    """
    
    def __init__(self, params_SA: Dict[str, Any] = None):
        """
        Inicializa Simulated Annealing con parámetros.
        
        Args:
            params_SA: Dict con parámetros
                - T_inicial: temperatura inicial (default 100.0)
                - T_minima: temperatura final (default 0.1)
                - alpha: factor enfriamiento (default 0.95)
                - iteraciones_por_temp: int (default 50)
                - seed: int para reproducibilidad (default 42)
        """
        if params_SA is None:
            params_SA = {}
        
        self.T_inicial = params_SA.get('T_inicial', 100.0)
        self.T_minima = params_SA.get('T_minima', 0.1)
        self.alpha = params_SA.get('alpha', 0.95)
        self.iteraciones_por_temp = params_SA.get('iteraciones_por_temp', 50)
        self.seed = params_SA.get('seed', 42)
        
        random.seed(self.seed)
        
        self.historico_Z = []
        self.historico_T = []
        self.iteraciones_totales = 0
        self.base_conocimiento = BaseConocimiento()
    
    
    def generar_solucion_inicial(self, punto_A: int, punto_B: int,
                                 fecha: str, hora_salida: str) -> Dict[str, Any]:
        """
        Genera una solución inicial (ruta directa o con 1 transbordo).
        
        Strategy: buscar ruta directa si existe, sino usar transbordo.
        """
        parada_A = obtener_parada(punto_A)
        parada_B = obtener_parada(punto_B)
        
        if not parada_A or not parada_B:
            raise ValueError(f"Paradas inválidas: A={punto_A}, B={punto_B}")
        
        rutas_directas = obtener_rutas_conectan(punto_A, punto_B)
        
        if rutas_directas:
            ruta = random.choice(rutas_directas)
            solucion = self._crear_solucion_desde_rutas([ruta], punto_A, punto_B, hora_salida)
            solucion['num_transbordes'] = 0
            return solucion
        
        rutas_desde_A = self._obtener_rutas_desde(punto_A)
        if not rutas_desde_A:
            raise ValueError(f"No hay rutas desde parada {punto_A}")
        
        ruta_1 = random.choice(rutas_desde_A)
        parada_intermedia = ruta_1['parada_destino']
        
        rutas_hacia_B = self._obtener_rutas_hacia(punto_B)
        if not rutas_hacia_B:
            rutas_hacia_B = self._obtener_rutas_cercanas_a_parada(punto_B, radio_km=5)
        
        if rutas_hacia_B:
            ruta_2 = random.choice(rutas_hacia_B)
            solucion = self._crear_solucion_desde_rutas(
                [ruta_1, ruta_2], punto_A, punto_B, hora_salida, transbordo=True
            )
            solucion['num_transbordes'] = 1
            return solucion
        
        todas_rutas = obtener_todas_rutas()
        ruta_cercana = min(todas_rutas, 
                          key=lambda r: distancia_euclidiana(
                              obtener_parada(r['parada_destino'])['latitud'],
                              obtener_parada(r['parada_destino'])['longitud'],
                              parada_B['latitud'],
                              parada_B['longitud']
                          ))
        
        solucion = self._crear_solucion_desde_rutas([ruta_cercana], punto_A, punto_B, hora_salida)
        solucion['num_transbordes'] = 0
        return solucion
    
    
    def generar_vecino(self, solucion_actual: Dict[str, Any], 
                      fecha: str, hora_salida: str) -> Dict[str, Any]:
        """
        Genera solución vecina mediante operador de movimiento.
        
        Movimientos posibles:
        1. Cambiar una ruta por alternativa
        2. Reordenar rutas (si aplica)
        3. Cambiar parada de transbordo
        
        Args:
            solucion_actual: Solución para perturbar
            fecha: Fecha del viaje
            hora_salida: Hora de salida
        
        Returns:
            Nueva solución vecina
        """
        punto_A = solucion_actual.get('punto_A')
        punto_B = solucion_actual.get('punto_B')
        rutas = solucion_actual.get('rutas_secuencia', [])
        
        if not rutas:
            return self.generar_solucion_inicial(punto_A, punto_B, fecha, hora_salida)
        
        tipo_movimiento = random.choice(['cambiar_ruta', 'cambiar_transbordo'])
        vecino = solucion_actual.copy()
        rutas_vecino = [r.copy() for r in rutas]
        
        if tipo_movimiento == 'cambiar_ruta':
            idx_ruta = random.randint(0, len(rutas_vecino) - 1)
            ruta_actual = rutas_vecino[idx_ruta]
            
            rutas_alternativas = obtener_rutas_conectan(
                ruta_actual['parada_inicio'],
                ruta_actual['parada_destino']
            )
            
            if len(rutas_alternativas) > 1:
                ruta_nueva = random.choice(
                    [r for r in rutas_alternativas if r['id'] != ruta_actual['id']]
                )
                rutas_vecino[idx_ruta] = ruta_nueva
        
        elif tipo_movimiento == 'cambiar_transbordo' and len(rutas_vecino) > 1:
            idx_transbordo = random.randint(0, len(rutas_vecino) - 2)
            parada_destino_ruta1 = rutas_vecino[idx_transbordo]['parada_destino']
            
            paradas_cercanas = [
                p for p in PARADAS.values() 
                if p['id'] != parada_destino_ruta1
            ]
            
            if paradas_cercanas:
                parada_nueva = random.choice(paradas_cercanas)
                rutas_vecino[idx_transbordo]['parada_destino'] = parada_nueva['id']
        
        vecino['rutas_secuencia'] = rutas_vecino
        self._actualizar_metricas_solucion(vecino, hora_salida)
        
        return vecino
    

    
    def criterio_metropolis(self, delta_Z: float, T: float) -> bool:
        """
        Criterio de Metropolis para aceptar movimiento.
        
        Si delta_Z < 0 (mejora): acepta siempre.
        Si delta_Z >= 0 (empeora): acepta con probabilidad P = exp(-delta_Z / T).
        
        Args:
            delta_Z: Cambio en función objetivo (Z_nuevo - Z_actual)
            T: Temperatura actual
        
        Returns:
            bool: True si aceptar, False si rechazar
        """
        if delta_Z < 0:
            return True  # Mejora, aceptar siempre
        
        if T <= 0:
            return False  # Temperatura 0, no aceptar peoras
        
        probabilidad = math.exp(-delta_Z / T)
        return random.random() < probabilidad
    
    
    def resolver(self, punto_A: int, punto_B: int, 
                fecha: str, hora_salida: str,
                verbose: bool = False) -> Dict[str, Any]:
        """
        Ejecuta Simulated Annealing para encontrar ruta óptima.
        
        Pseudocódigo (especificación):
        1. Generar solución inicial
        2. T = T_inicial
        3. MIENTRAS T > T_min:
             Para k = 1 hasta iteraciones_por_temp:
               a) Generar vecino
               b) Calcular delta_Z
               c) Aceptar con criterio Metropolis
               d) Si mejora: actualizar mejor_solucion
          T = T * alpha
        
        Args:
            punto_A: ID parada origen
            punto_B: ID parada destino
            fecha: Fecha viaje 'YYYY-MM-DD'
            hora_salida: Hora 'HH:MM'
            verbose: Si True, imprime progreso
        
        Returns:
            Dict con mejor_solucion, Z_mejor, históricos, etc.
        """
        if verbose:
            print(f"\n{'='*60}")
            print(f"SIMULATED ANNEALING - Búsqueda ruta óptima")
            print(f"{'='*60}")
            print(f"De: Parada {punto_A} ({obtener_parada(punto_A)['nombre']})")
            print(f"A:  Parada {punto_B} ({obtener_parada(punto_B)['nombre']})")
            print(f"Fecha: {fecha}, Salida: {hora_salida}")
            print(f"Parámetros SA: T={self.T_inicial}, alpha={self.alpha}, iter/T={self.iteraciones_por_temp}")
            print(f"{'='*60}\n")
        
        solucion_actual = self.generar_solucion_inicial(punto_A, punto_B, fecha, hora_salida)
        Z_actual = calcular_Z(solucion_actual)
        solucion_actual['Z'] = Z_actual
        
        mejor_solucion = solucion_actual.copy()
        Z_mejor = Z_actual
        
        self.historico_Z = [Z_actual]
        self.historico_T = []
        self.iteraciones_totales = 0
        
        T = self.T_inicial
        iteracion_global = 0
        
        while T > self.T_minima:
            self.historico_T.append(T)
            
            for k in range(self.iteraciones_por_temp):
                iteracion_global += 1
                self.iteraciones_totales = iteracion_global
                
                # a) Generar vecino
                vecino = self.generar_vecino(solucion_actual, fecha, hora_salida)
                Z_vecino = calcular_Z(vecino)
                vecino['Z'] = Z_vecino
                
                # b) Calcular delta
                delta_Z = Z_vecino - Z_actual
                
                # c) Criterio Metropolis
                if self.criterio_metropolis(delta_Z, T):
                    solucion_actual = vecino
                    Z_actual = Z_vecino
                    
                    # d) Actualizar mejor solución
                    if Z_vecino < Z_mejor:
                        mejor_solucion = vecino.copy()
                        Z_mejor = Z_vecino
                        
                        if verbose and iteracion_global % 25 == 0:
                            print(f"Iter {iteracion_global}: Mejora encontrada, Z={Z_mejor:.2f}")
                
                self.historico_Z.append(Z_actual)
            
            T = T * self.alpha
        
        # Aplicar reglas a solución final
        mejor_solucion, log_reglas = self.base_conocimiento.aplicar_todas_reglas(
            mejor_solucion, fecha, hora_salida
        )
        mejor_solucion['Z'] = calcular_Z(mejor_solucion)
        
        resultado = {
            'mejor_solucion': mejor_solucion,
            'Z_mejor': mejor_solucion['Z'],
            'iteraciones': self.iteraciones_totales,
            'historico_Z': self.historico_Z,
            'historico_T': self.historico_T,
            'temperatura_final': T,
            'punto_A': punto_A,
            'punto_B': punto_B,
            'fecha': fecha,
            'hora_salida': hora_salida,
            'log_reglas': log_reglas,
        }
        
        if verbose:
            print(f"\nRESULTADO FINAL:")
            print(f"  Iteraciones: {self.iteraciones_totales}")
            print(f"  Z mejor: {mejor_solucion['Z']:.2f}")
            print(f"  Convergencia: {(1 - mejor_solucion['Z']/self.historico_Z[0])*100:.1f}% mejora")
            print(f"  Temperatura final: {T:.4f}")
        
        return resultado
    
    
    def _crear_solucion_desde_rutas(self, rutas: List[Dict], punto_A: int, punto_B: int,
                                   hora_salida: str, transbordo: bool = False) -> Dict[str, Any]:
        """Crea estructura de solución a partir de lista de rutas."""
        tiempo_total = sum(r.get('tiempo_minutos', 0) for r in rutas)
        
        if transbordo:
            tiempo_total += 10 
        
        hora_llegada = sumar_minutos_a_hora(hora_salida, tiempo_total)
        distancia_total = calcular_distancia_total({'rutas_secuencia': rutas})
        
        # Usar la lógica correcta de tarifa Tullave
        num_transbordes = len(rutas) - 1
        if num_transbordes <= 1:
            costo_total = TARIFA_PASAJE_INTEGRADO_2026_COP  # 1 pasaje (transbordo gratis)
        else:
            costo_total = num_transbordes * TARIFA_PASAJE_INTEGRADO_2026_COP
        
        solucion = {
            'punto_A': punto_A,
            'punto_B': punto_B,
            'rutas_secuencia': rutas,
            'distancia_total_km': distancia_total,
            'costo_total': costo_total,
            'tiempo_total_minutos': tiempo_total,
            'hora_salida': hora_salida,
            'hora_llegada': hora_llegada,
            'tiempo_transbordo_minutos': 10 if transbordo else 0,
        }
        
        return solucion
    
    
    def _obtener_rutas_desde(self, parada_id: int) -> List[Dict]:
        """Obtiene todas las rutas que salen de una parada."""
        return [r for r in obtener_todas_rutas() if r['parada_inicio'] == parada_id]
    
    
    def _obtener_rutas_hacia(self, parada_id: int) -> List[Dict]:
        """Obtiene todas las rutas que llegan a una parada."""
        return [r for r in obtener_todas_rutas() if r['parada_destino'] == parada_id]
    
    
    def _obtener_rutas_cercanas_a_parada(self, parada_id: int, radio_km: float = 3.0) -> List[Dict]:
        """Obtiene rutas cuya parada destino está cercana a parada_id."""
        parada_target = obtener_parada(parada_id)
        rutas_cercanas = []
        
        for ruta in obtener_todas_rutas():
            parada_destino = obtener_parada(ruta['parada_destino'])
            dist = distancia_euclidiana(
                parada_target['latitud'], parada_target['longitud'],
                parada_destino['latitud'], parada_destino['longitud']
            )
            if dist <= radio_km:
                rutas_cercanas.append(ruta)
        
        return rutas_cercanas
    
    
    def _actualizar_metricas_solucion(self, solucion: Dict, hora_salida: str):
        """Recalcula métricas de una solución."""
        rutas = solucion.get('rutas_secuencia', [])
        tiempo_viaje = sum(r.get('tiempo_minutos', 0) for r in rutas)
        tiempo_transbordo = solucion.get('tiempo_transbordo_minutos', 0)
        tiempo_total = tiempo_viaje + tiempo_transbordo
        
        solucion['tiempo_total_minutos'] = tiempo_total
        solucion['hora_llegada'] = sumar_minutos_a_hora(hora_salida, tiempo_total)
        solucion['distancia_total_km'] = calcular_distancia_total(solucion)
        
        # Calcular num_transbordes basado en len(rutas_secuencia)
        num_transbordes = max(0, len(rutas) - 1)
        solucion['num_transbordes'] = num_transbordes
        
        # Calcular costo basado en num_transbordes
        if num_transbordes <= 1:
            costo_total = TARIFA_PASAJE_INTEGRADO_2026_COP  # Transbordo gratis
        else:
            costo_total = num_transbordes * TARIFA_PASAJE_INTEGRADO_2026_COP
        solucion['costo_total'] = costo_total



if __name__ == '__main__':
    print("=== SIMULATED ANNEALING - PRUEBAS ===\n")
    
    params = {
        'T_inicial': 100.0,
        'T_minima': 0.1,
        'alpha': 0.95,
        'iteraciones_por_temp': 40,
        'seed': 42,
    }
    
    sa = SimulatedAnnealing(params)
    
    resultado = sa.resolver(
        punto_A=1,  # Suba
        punto_B=6,  # Centro Comercial
        fecha='2026-03-30',
        hora_salida='06:45',
        verbose=True
    )
    
    print("\n=== MEJOR SOLUCIÓN ENCONTRADA ===")
    mejor = resultado['mejor_solucion']
    print(f"Rutas: {[r['id'] for r in mejor['rutas_secuencia']]}")
    print(f"Distancia: {mejor['distancia_total_km']} km")
    print(f"Costo: ${mejor['costo_total']}")
    print(f"Tiempo: {mejor['tiempo_total_minutos']} min")
    print(f"Llegada: {mejor['hora_llegada']}")
    print(f"Z: {mejor['Z']}")
