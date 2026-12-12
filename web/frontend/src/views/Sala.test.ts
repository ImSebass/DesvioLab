import { describe, expect, it } from 'vitest';
import { parrafos, separarCitas } from './Sala';

describe('separarCitas (CL-AUD-06)', () => {
  it('quita las citas de ruta del texto visible y las conserva sin repetir', () => {
    const r = separarCitas('El agente no recomienda desviar [recomendaciones_agente.valor_esperado_continuar]. La calidad es 75 % [estado_actual.q] y baja [estado_actual.q].');
    expect(r.texto).toBe('El agente no recomienda desviar. La calidad es 75 % y baja.');
    expect(r.citas).toEqual(['recomendaciones_agente.valor_esperado_continuar', 'estado_actual.q']);
  });
  it('admite índices en la ruta', () => {
    const r = separarCitas('Primer evento [eventos[0].t_h] listo.');
    expect(r.texto).toBe('Primer evento listo.');
    expect(r.citas).toEqual(['eventos[0].t_h']);
  });
  it('no toca corchetes que no son citas', () => {
    const r = separarCitas('Rango [0, 1] y nota [a] y [Ver] sin cambios.');
    expect(r.texto).toBe('Rango [0, 1] y nota [a] y [Ver] sin cambios.');
    expect(r.citas).toEqual([]);
  });
  it('conserva la división en párrafos tras limpiar', () => {
    const { texto } = separarCitas('Uno [a.b].\n\nDos [c_d].');
    expect(parrafos(texto)).toEqual(['Uno.', 'Dos.']);
  });
});
