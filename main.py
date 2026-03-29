"""
main.py - Punto de entrada. Ejecuta el sistema de enrutamiento con casos de uso.
"""

import os
import sys
from datetime import datetime
from typing import Dict, Any, List

from sa_algoritmo import SimulatedAnnealing
from datos_bogota import (
    obtener_parada, obtener_todas_paradas, CASOS_PRUEBA
)
from restricciones import es_solucion_factible
from funciones_objetivo import resumen_objetivo, mejora_vs_base


def crear_carpeta_resultados():
    """Crea carpeta de resultados si no existe."""
    if not os.path.exists('resultados'):
        os.makedirs('resultados')


def formatear_solucion(solucion: Dict[str, Any], caso_nombre: str, 
                      es_factible: bool) -> str:
    """Formatea una solución para impresión."""
    output = []
    output.append("\n" + "="*70)
    output.append("CASO: " + caso_nombre)
    output.append("="*70)
    
    punto_A = obtener_parada(solucion['punto_A'])
    punto_B = obtener_parada(solucion['punto_B'])
    
    output.append("\nORIGEN -> DESTINO: " + punto_A['nombre'] + " -> " + punto_B['nombre'])
    output.append("Hora salida: " + str(solucion.get('hora_salida', 'N/A')))
    output.append("Hora llegada: " + str(solucion.get('hora_llegada', 'N/A')))
    estado = "[OK] FACTIBLE" if es_factible else "[NO] NO FACTIBLE"
    output.append("Estado factibilidad: " + estado)
    
    rutas = solucion.get('rutas_secuencia', [])
    num_transbordes_real = max(0, len(rutas) - 1)
    
    if num_transbordes_real > 0:
        output.append(f"Transbordes en la ruta: {num_transbordes_real}")
    
    output.append("\n" + "-"*70)
    
    if len(rutas) == 0:
        output.append("SIN RUTAS DISPONIBLES")
    elif len(rutas) == 1:
        output.append("RUTA SELECCIONADA:")
        output.append("-"*70)
        
        ruta = rutas[0]
        parada_inicio = obtener_parada(ruta.get('parada_inicio'))
        parada_fin = obtener_parada(ruta.get('parada_destino'))
        nombre_parada_inicio = parada_inicio['nombre'] if parada_inicio else f"Parada {ruta.get('parada_inicio')}"
        nombre_parada_fin = parada_fin['nombre'] if parada_fin else f"Parada {ruta.get('parada_destino')}"
        
        output.append(f"\n  Ruta: {ruta.get('id')} ({ruta.get('tipo', 'N/A')})")
        output.append(f"  {nombre_parada_inicio} -> {nombre_parada_fin}")
        output.append(f"  Distancia: {ruta.get('distancia_km', 0)} km | Tiempo: {ruta.get('tiempo_minutos', 0)} min | Ocupacion: {ruta.get('ocupacion', 0):.0%}")
    else:
        output.append(f"SECUENCIA DE RUTAS ({len(rutas)} tramos):")
        output.append("-"*70)
        
        for i, ruta in enumerate(rutas, 1):
            parada_inicio = obtener_parada(ruta.get('parada_inicio'))
            parada_fin = obtener_parada(ruta.get('parada_destino'))
            nombre_parada_inicio = parada_inicio['nombre'] if parada_inicio else f"Parada {ruta.get('parada_inicio')}"
            nombre_parada_fin = parada_fin['nombre'] if parada_fin else f"Parada {ruta.get('parada_destino')}"
            
            output.append(f"\n  [{i}] {ruta.get('id')} ({ruta.get('tipo', 'N/A')})")
            output.append(f"      {nombre_parada_inicio} -> {nombre_parada_fin}")
            output.append(f"      {ruta.get('distancia_km', 0)} km | {ruta.get('tiempo_minutos', 0)} min | Ocupacion: {ruta.get('ocupacion', 0):.0%}")
            
            if i < len(rutas):
                output.append(f"      |TRANSBORDO|")
    
    output.append("\n" + "-"*70)
    output.append("METRICAS:")
    output.append("-"*70)
    output.append(f"Distancia: {solucion.get('distancia_total_km', 0):.1f} km")
    output.append(f"Costo: ${solucion.get('costo_total', 0):,.0f}")
    output.append(f"Tiempo: {solucion.get('tiempo_total_minutos', 0):.0f} min")
    output.append(f"Z (función objetivo): {solucion.get('Z', 0):.2f}")
    output.append(f"Calidad: {'EXCELENTE' if solucion.get('Z', 0) < 1600 else 'BUENA' if solucion.get('Z', 0) < 2900 else 'ACEPTABLE'}")
    
    output.append("\n" + "="*70)
    
    return '\n'.join(output)


def ejecutar_caso_uso(sa: SimulatedAnnealing, caso: Dict[str, Any], 
                     nombre_caso: str, verbose: bool = True) -> Dict[str, Any]:
    """
    Ejecuta un caso de uso y retorna resultado.
    """
    if verbose:
        print(f"\nEjecutando: {nombre_caso}")
        desc = caso.get('descripcion', 'N/A').replace('→', '->')
        print(f"Descripcion: {desc}")
        print("Procesando... (esto puede tomar unos segundos)")
    
    try:
        resultado = sa.resolver(
            punto_A=caso['punto_A'],
            punto_B=caso['punto_B'],
            fecha=caso['fecha'],
            hora_salida=caso['hora_salida'],
            verbose=False
        )
        
        mejor_solucion = resultado['mejor_solucion']
        
        # Validar factibilidad
        es_factible, reporte_restricciones = es_solucion_factible(
            mejor_solucion,
            {},
            caso['fecha'],
            caso['hora_salida'],
            verbose=False
        )
        
        # Calcular mejora
        Z_base = sa.historico_Z[0] if sa.historico_Z else mejor_solucion['Z']
        mejora_pct = mejora_vs_base(mejor_solucion['Z'], Z_base)
        
        # Enriquecer resultado
        mejor_solucion['es_factible'] = es_factible
        mejor_solucion['reporte_restricciones'] = reporte_restricciones
        mejor_solucion['iteraciones_SA'] = resultado['iteraciones']
        mejor_solucion['mejora_pct'] = mejora_pct
        
        return {
            'nombre': nombre_caso,
            'exito': True,
            'solucion': mejor_solucion,
            'es_factible': es_factible,
            'resultado_completo': resultado,
        }
    
    except Exception as e:
        return {
            'nombre': nombre_caso,
            'exito': False,
            'error': str(e),
        }


def generar_reporte(resultados: List[Dict[str, Any]]) -> str:
    """Genera reporte de todos los casos."""
    lineas = []
    
    lineas.append("="*70)
    lineas.append("REPORTE DE EJECUCIÓN - SISTEMA INTELIGENTE DE ENRUTAMIENTO")
    lineas.append("="*70)
    lineas.append(f"Fecha ejecución: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lineas.append(f"Total casos ejecutados: {len(resultados)}")
    
    exitosos = [r for r in resultados if r['exito']]
    lineas.append(f"Casos exitosos: {len(exitosos)}/{len(resultados)}")
    
    factibles = [r for r in exitosos if r.get('es_factible')]
    lineas.append(f"Soluciones factibles: {len(factibles)}/{len(exitosos)}")
    
    lineas.append("\n" + "="*70)
    lineas.append("DETALLE POR CASO:")
    lineas.append("="*70)
    
    for r in resultados:
        lineas.append(f"\n{r['nombre']}:")
        if r['exito']:
            solucion = r['solucion']
            lineas.append(f"  [OK] Exitoso")
            lineas.append(f"  - Z: {solucion.get('Z', 'N/A'):.2f}")
            lineas.append(f"  - Factible: {'SI' if r['es_factible'] else 'NO'}")
            lineas.append(f"  - Mejora: {solucion.get('mejora_pct', 'N/A')}%")
            lineas.append(f"  - Iteraciones: {solucion.get('iteraciones_SA', 'N/A')}")
        else:
            lineas.append(f"  ✗ Error: {r.get('error', 'Desconocido')}")
    
    lineas.append("\n" + "="*70)
    lineas.append("FIN DEL REPORTE")
    lineas.append("="*70)
    
    return '\n'.join(lineas)


def main():
    """Función principal."""
    print("\n" + "="*70)
    print("SISTEMA INTELIGENTE DE ENRUTAMIENTO EN TRANSPORTE MASIVO")
    print("Bogotá - 2026")
    print("Algoritmo: Simulated Annealing con Reglas Lógicas")
    print("="*70)
    
    # Crear carpeta de resultados
    crear_carpeta_resultados()
    
    # Configurar Simulated Annealing
    params_SA = {
        'T_inicial': 100.0,
        'T_minima': 0.1,
        'alpha': 0.95,
        'iteraciones_por_temp': 50,
        'seed': 42,
    }
    
    sa = SimulatedAnnealing(params_SA)
    
    # Casos de uso
    casos = [
        ('Caso 1', CASOS_PRUEBA['caso_1']),
        ('Caso 2', CASOS_PRUEBA['caso_2']),
        ('Caso 3', CASOS_PRUEBA['caso_3']),
        ('Caso 4', CASOS_PRUEBA['caso_4']),
        ('Caso 5', CASOS_PRUEBA['caso_5']),
    ]
    
    # Ejecutar casos
    print(f"\nEjecutando {len(casos)} casos de uso...")
    print("-"*70)
    
    resultados_ejecucion = []
    salidas_formateadas = []
    
    for nombre_caso, caso in casos:
        resultado = ejecutar_caso_uso(sa, caso, nombre_caso, verbose=True)
        resultados_ejecucion.append(resultado)
        
        if resultado['exito']:
            salida_formateada = formatear_solucion(
                resultado['solucion'],
                nombre_caso,
                resultado['es_factible']
            )
            salidas_formateadas.append(salida_formateada)
            print(f"  [OK] {nombre_caso}: Completado (Z={resultado['solucion']['Z']:.2f})")
        else:
            print(f"  [NO] Error: {resultado['error']}")
    
    # Imprimir resultados
    print("\n" + "="*70)
    print("RESULTADOS DETALLADOS")
    print("="*70)
    
    for salida in salidas_formateadas:
        print(salida)
    
    # Generar reporte
    reporte = generar_reporte(resultados_ejecucion)
    print(reporte)
    
    # Guardar reporte en archivo
    ruta_reporte = os.path.join('resultados', 'pruebas.txt')
    with open(ruta_reporte, 'w', encoding='utf-8') as f:
        f.write(reporte)
        f.write("\n\n" + "="*70)
        f.write("\nDETALLE COMPLETO DE SOLUCIONES:\n")
        f.write("="*70 + "\n")
        for salida in salidas_formateadas:
            f.write(salida)
    
    print(f"\n[OK] Reporte guardado en: {ruta_reporte}")
    
    # Resumen final
    exitosos = len([r for r in resultados_ejecucion if r['exito']])
    factibles = len([r for r in resultados_ejecucion if r['exito'] and r.get('es_factible')])
    
    print("\n" + "="*70)
    print("EJECUCION COMPLETADA")
    print(f"Casos: {len(casos)} | Exitosos: {exitosos} | Factibles: {factibles}")
    print("="*70)


if __name__ == '__main__':
    main()
