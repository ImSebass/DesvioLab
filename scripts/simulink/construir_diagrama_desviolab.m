%% construir_diagrama_desviolab.m — Diagrama de bloques de DesvioLab en Simulink (T-59)
%
% Arma por código el modelo DesvioLab_bloques.slx con un subsistema por bloque del modelo de CLAUDE.md §3
% (perturbaciones, Arrhenius, calidad, movimiento, decisión, inventario y flujos, co-flujos e indicadores),
% lo guarda junto a este script y exporta las imágenes:
%
%   web/public/img/diagrama_bloques_simulink.png            (la muestra la vista «Modelo» del sitio)
%   docs/02_modelo_matematico/figuras/diagrama_bloques_simulink.png
%   docs/02_modelo_matematico/figuras/simulink_<subsistema>.png   (interior de cada subsistema)
%
% Uso: en MATLAB con Simulink (R2020a o posterior, que lee los .m en UTF-8), con la carpeta del repositorio como carpeta actual:
%   >> run('scripts/simulink/construir_diagrama_desviolab.m')
%
% Alcance (léase antes de usar el modelo para algo más que la figura):
% - Es un diagrama ESTRUCTURAL. La implementación de referencia es sim_core (Python): RK4 con dt = 0,25 h,
%   localización de eventos por bisección, incertidumbre Monte Carlo y estrategias E2R y E3 con el agente.
% - El modelo se puede simular para el caso nominal de la fresa en D3 con E1 o E2 (ode4 = RK4, paso 0,25 h),
%   pero sin bisección de eventos: llegadas, cruces de umbral y la decisión ocurren en el paso siguiente,
%   así que los valores pueden diferir algo de sim_core. E2R y E3 (agente, operador, confianza) no se
%   implementan aquí: el bloque «Decisión» lo indica.
% - El script se escribió sin acceso a MATLAB y NO se ha probado (no hay Simulink en el equipo donde se
%   escribió). Si una versión de Simulink rechaza alguna llamada, el mensaje de error dice cuál.

%% Parámetros (CLAUDE.md §2, §4 y §5: fresa, escenario D3 nominal)
kref = 0.0040;      % h^-1, fresa a 4 °C
Ea = 36.7e3;        % J/mol
Rg = 8.314;         % J/(mol·K)
Tref = 277.15;      % K
L = 200;  LP = 80;  v0 = 30;            % km, km, km/h
Q0 = 0.85;  QminE = 0.70;  QminD = 0.50;  Qd = 0.75;  alpha = 0.70;
tau_u = 1;  tau_W = 1;  I0 = 1000;  tf = 72;
ceps = 1e-9;
tini = 2;  dur = 36;  cdis = 0;  Tdis = 4;   % D3 nominal: bloqueo total de 36 h desde t = 2 h
usar_regla = 1;     % 1 = E2 (desvío por regla), 0 = E1 (nunca desvía)

%% Modelo
modelo = 'DesvioLab_bloques';
carpeta = fileparts(mfilename('fullpath'));
raiz = fileparts(fileparts(carpeta));
if bdIsLoaded(modelo), close_system(modelo, 0); end
new_system(modelo);
set_param(modelo, 'Solver', 'ode4', 'FixedStep', '0.25', 'StopTime', 'tf');

% Subsistemas con sus puertos (el orden fija el número de puerto)
crear_subsistema(modelo, 'Perturbaciones c(t), T(t)', {'t'}, {'c', 'T_C'}, [130 60 300 160]);
crear_subsistema(modelo, 'Arrhenius k(T) (2)', {'T_C'}, {'k'}, [380 110 530 170]);
crear_subsistema(modelo, 'Calidad Q (1)', {'k'}, {'Q'}, [610 110 760 170]);
crear_subsistema(modelo, 'Movimiento X, Y (9)-(10)', {'c', 'delta'}, {'X', 'Y', 'a_E', 'a_D'}, [380 260 560 380]);
crear_subsistema(modelo, 'Decision delta (7'') E1-E2', {'Q', 'X', 'c', 'k'}, {'delta'}, [840 100 1010 220]);
crear_subsistema(modelo, 'Inventario y flujos (3)-(6)', {'Q', 'delta', 'a_E', 'a_D'}, ...
    {'I', 'E', 'R', 'W', 'F_E', 'F_D', 'phi'}, [840 300 1010 480]);
crear_subsistema(modelo, 'Co-flujos de calidad (11)', {'F_E', 'F_D', 'Q'}, {'S_E', 'S_R'}, [1100 380 1260 470]);
crear_subsistema(modelo, 'Indicadores (8)', {'S_E', 'S_R', 'W', 'I', 'Q', 'delta'}, ...
    {'Valor_rec_pct', 'Desperdicio_pct', 'IR'}, [1340 280 1510 440]);

PERT = 'Perturbaciones c(t), T(t)';  ARR = 'Arrhenius k(T) (2)';  CAL = 'Calidad Q (1)';
MOV = 'Movimiento X, Y (9)-(10)';  DEC = 'Decision delta (7'') E1-E2';
INV = 'Inventario y flujos (3)-(6)';  COF = 'Co-flujos de calidad (11)';  IND = 'Indicadores (8)';

%% Interior de cada subsistema
% Perturbaciones: ventana de la disrupción [tini, tini + dur)
s = [modelo '/' PERT];
fcn(s, 'c(t)', '1-(1-cdis)*(u(1)>=tini)*(u(1)<tini+dur)', [120 30 330 60]);
fcn(s, 'T(t) en C', '4+(Tdis-4)*(u(1)>=tini)*(u(1)<tini+dur)', [120 100 330 130]);
linea(s, 't/1', 'c(t)/1');  linea(s, 't/1', 'T(t) en C/1');
linea(s, 'c(t)/1', 'c/1');  linea(s, 'T(t) en C/1', 'T_C/1');

% Arrhenius: °C -> K antes de la exponencial
s = [modelo '/' ARR];
fcn(s, 'k(T)', 'kref*exp(Ea/Rg*(1/Tref-1/(u(1)+273.15)))', [120 30 380 60]);
linea(s, 'T_C/1', 'k(T)/1');  linea(s, 'k(T)/1', 'k/1');

% Calidad: dQ/dt = -k Q
s = [modelo '/' CAL];
bloque(s, 'simulink/Math Operations/Product', 'k*Q', [120 30 150 70]);
bloque(s, 'simulink/Math Operations/Gain', 'signo menos', [190 35 220 65], 'Gain', '-1');
bloque(s, 'simulink/Continuous/Integrator', 'Q(t)', [260 35 290 65], 'InitialCondition', 'Q0');
linea(s, 'k/1', 'k*Q/1');  linea(s, 'k*Q/1', 'signo menos/1');  linea(s, 'signo menos/1', 'Q(t)/1');
linea(s, 'Q(t)/1', 'k*Q/2');  linea(s, 'Q(t)/1', 'Q/1');

% Movimiento: X por la ruta principal (c solo en X >= LP); Y de regreso/avance a Pamplona tras el desvío
s = [modelo '/' MOV];
mux(s, 'mux dX', 3, [100 20 105 90]);
fcn(s, 'dX_dt', '(1-u(2))*(u(3)<L)*v0*((u(3)<LP)+(u(3)>=LP)*u(1))', [150 40 420 70]);
bloque(s, 'simulink/Continuous/Integrator', 'X(t)', [460 40 490 70], 'InitialCondition', '0');
fcn(s, 'habilita', '1-u(1)', [150 150 220 180]);
bloque(s, 'simulink/Ports & Subsystems/Enabled Subsystem', 'X(t_delta) congelada', [280 140 380 200]);
mux(s, 'mux dY', 3, [430 230 435 300]);
fcn(s, 'dY_dt', 'u(1)*(u(2)<abs(u(3)-LP))*v0', [480 250 660 280]);
bloque(s, 'simulink/Continuous/Integrator', 'Y(t)', [700 250 730 280], 'InitialCondition', '0');
mux(s, 'mux aE', 2, [560 100 565 150]);
fcn(s, 'a_E calc', '(u(1)>=L)*(1-u(2))', [600 110 720 140]);
mux(s, 'mux aD', 3, [770 230 775 300]);
fcn(s, 'a_D calc', 'u(1)*(u(2)>=abs(u(3)-LP))', [810 250 960 280]);
linea(s, 'c/1', 'mux dX/1');  linea(s, 'delta/1', 'mux dX/2');  linea(s, 'X(t)/1', 'mux dX/3');
linea(s, 'mux dX/1', 'dX_dt/1');  linea(s, 'dX_dt/1', 'X(t)/1');  linea(s, 'X(t)/1', 'X/1');
linea(s, 'delta/1', 'habilita/1');  linea(s, 'habilita/1', 'X(t_delta) congelada/Enable');
linea(s, 'X(t)/1', 'X(t_delta) congelada/1');
linea(s, 'delta/1', 'mux dY/1');  linea(s, 'Y(t)/1', 'mux dY/2');  linea(s, 'X(t_delta) congelada/1', 'mux dY/3');
linea(s, 'mux dY/1', 'dY_dt/1');  linea(s, 'dY_dt/1', 'Y(t)/1');  linea(s, 'Y(t)/1', 'Y/1');
linea(s, 'X(t)/1', 'mux aE/1');  linea(s, 'delta/1', 'mux aE/2');  linea(s, 'mux aE/1', 'a_E calc/1');
linea(s, 'a_E calc/1', 'a_E/1');
linea(s, 'delta/1', 'mux aD/1');  linea(s, 'Y(t)/1', 'mux aD/2');  linea(s, 'X(t_delta) congelada/1', 'mux aD/3');
linea(s, 'mux aD/1', 'a_D calc/1');  linea(s, 'a_D calc/1', 'a_D/1');

% Decisión: Q_est miope (7') sin dividir por cero (c + ceps; con c = 0 el exponente es enorme y Q_est = 0),
% alerta Q_est < Q_d y enclavamiento de delta con un Memory. E2R y E3 viven en sim_core/strategies.py.
s = [modelo '/' DEC];
dpre = '(LP-u(2))*(u(2)<LP)';
dpost = '((L-u(2))*(u(2)>=LP)*(u(2)<L)+(L-LP)*(u(2)<LP))';
qest = sprintf('u(1)*exp(-u(4)*(%s/v0+%s/(v0*(u(3)+ceps))))', dpre, dpost);
mux(s, 'mux Qest', 4, [100 20 105 120]);
fcn(s, 'Q_est (7'')', qest, [150 55 560 85]);
fcn(s, 'alerta E2', 'usar_regla*(u(1)<Qd)', [600 55 720 85]);
mux(s, 'mux latch', 2, [760 50 765 110]);
fcn(s, 'enclavar', '(u(1)+u(2))>0', [800 65 880 95]);
bloque(s, 'simulink/Discrete/Memory', 'delta anterior', [800 140 840 170]);
entradas_dec = {'Q', 'X', 'c', 'k'};
for i = 1:4, linea(s, [entradas_dec{i} '/1'], sprintf('mux Qest/%d', i)); end
linea(s, 'mux Qest/1', 'Q_est (7'')/1');  linea(s, 'Q_est (7'')/1', 'alerta E2/1');
linea(s, 'alerta E2/1', 'mux latch/1');  linea(s, 'delta anterior/1', 'mux latch/2');
linea(s, 'mux latch/1', 'enclavar/1');  linea(s, 'enclavar/1', 'delta anterior/1');
linea(s, 'enclavar/1', 'delta/1');
anotar(s, 'E2R y E3 (agente IA, operador y confianza C_n) no se modelan aquí: ver sim_core/strategies.py', [150 200]);

% Inventario y flujos: rechazo enclavado phi y flujos (4)-(6)
s = [modelo '/' INV];
mux(s, 'mux phi', 2, [100 20 105 70]);
fcn(s, 'condicion phi', '((u(1)<QminD)+u(2)*(u(1)<QminE))>0', [140 30 330 60]);
mux(s, 'mux phi latch', 2, [370 25 375 75]);
fcn(s, 'enclavar phi', '(u(1)+u(2))>0', [410 35 490 65]);
bloque(s, 'simulink/Discrete/Memory', 'phi anterior', [410 90 450 120]);
mux(s, 'mux flujos', 5, [540 140 545 260]);
fcn(s, 'F_E (4)', '(1-u(1))*(1-u(2))*u(3)*u(5)/tau_u', [600 140 820 170]);
fcn(s, 'F_D (5)', 'u(1)*(1-u(2))*u(4)*u(5)/tau_u', [600 190 820 220]);
fcn(s, 'F_W (6)', 'u(2)*u(5)/tau_W', [600 240 820 270]);
bloque(s, 'simulink/Math Operations/Sum', 'dI_dt (3)', [870 190 900 230], 'Inputs', '---');
bloque(s, 'simulink/Continuous/Integrator', 'I(t)', [940 195 970 225], 'InitialCondition', 'I0');
bloque(s, 'simulink/Continuous/Integrator', 'E(t)', [940 300 970 330], 'InitialCondition', '0');
bloque(s, 'simulink/Continuous/Integrator', 'R(t)', [940 350 970 380], 'InitialCondition', '0');
bloque(s, 'simulink/Continuous/Integrator', 'W(t)', [940 400 970 430], 'InitialCondition', '0');
linea(s, 'Q/1', 'mux phi/1');  linea(s, 'a_E/1', 'mux phi/2');  linea(s, 'mux phi/1', 'condicion phi/1');
linea(s, 'condicion phi/1', 'mux phi latch/1');  linea(s, 'phi anterior/1', 'mux phi latch/2');
linea(s, 'mux phi latch/1', 'enclavar phi/1');  linea(s, 'enclavar phi/1', 'phi anterior/1');
linea(s, 'delta/1', 'mux flujos/1');  linea(s, 'enclavar phi/1', 'mux flujos/2');
linea(s, 'a_E/1', 'mux flujos/3');  linea(s, 'a_D/1', 'mux flujos/4');  linea(s, 'I(t)/1', 'mux flujos/5');
for f = {'F_E (4)', 'F_D (5)', 'F_W (6)'}, linea(s, 'mux flujos/1', [f{1} '/1']); end
linea(s, 'F_E (4)/1', 'dI_dt (3)/1');  linea(s, 'F_D (5)/1', 'dI_dt (3)/2');  linea(s, 'F_W (6)/1', 'dI_dt (3)/3');
linea(s, 'dI_dt (3)/1', 'I(t)/1');
linea(s, 'F_E (4)/1', 'E(t)/1');  linea(s, 'F_D (5)/1', 'R(t)/1');  linea(s, 'F_W (6)/1', 'W(t)/1');
linea(s, 'I(t)/1', 'I/1');  linea(s, 'E(t)/1', 'E/1');  linea(s, 'R(t)/1', 'R/1');  linea(s, 'W(t)/1', 'W/1');
linea(s, 'F_E (4)/1', 'F_E/1');  linea(s, 'F_D (5)/1', 'F_D/1');  linea(s, 'enclavar phi/1', 'phi/1');

% Co-flujos: dS_E/dt = F_E Q, dS_R/dt = F_D Q
s = [modelo '/' COF];
bloque(s, 'simulink/Math Operations/Product', 'F_E*Q', [150 30 180 70]);
bloque(s, 'simulink/Math Operations/Product', 'F_D*Q', [150 110 180 150]);
bloque(s, 'simulink/Continuous/Integrator', 'S_E(t)', [230 35 260 65], 'InitialCondition', '0');
bloque(s, 'simulink/Continuous/Integrator', 'S_R(t)', [230 115 260 145], 'InitialCondition', '0');
linea(s, 'F_E/1', 'F_E*Q/1');  linea(s, 'Q/1', 'F_E*Q/2');  linea(s, 'F_D/1', 'F_D*Q/1');  linea(s, 'Q/1', 'F_D*Q/2');
linea(s, 'F_E*Q/1', 'S_E(t)/1');  linea(s, 'F_D*Q/1', 'S_R(t)/1');
linea(s, 'S_E(t)/1', 'S_E/1');  linea(s, 'S_R(t)/1', 'S_R/1');

% Indicadores: valor recuperado, desperdicio e IR (8) = (1/tf) ∫ P/P0 dt
s = [modelo '/' IND];
mux(s, 'mux valor', 2, [100 20 105 70]);
fcn(s, 'valor (%)', '100*(u(1)+alpha*u(2))/(I0*Q0)', [140 30 360 60]);
bloque(s, 'simulink/Math Operations/Gain', 'por 100 sobre I0', [140 100 200 130], 'Gain', '100/I0');
mux(s, 'mux P', 5, [100 170 105 270]);
fcn(s, 'P sobre P0', '((1-u(5)+alpha*u(5))*u(1)*u(2)+u(3)+alpha*u(4))/(I0*Q0)', [140 205 500 235]);
bloque(s, 'simulink/Continuous/Integrator', 'integral de P sobre P0', [540 205 570 235], 'InitialCondition', '0');
bloque(s, 'simulink/Math Operations/Gain', 'por 1 sobre tf', [610 205 650 235], 'Gain', '1/tf');
linea(s, 'S_E/1', 'mux valor/1');  linea(s, 'S_R/1', 'mux valor/2');  linea(s, 'mux valor/1', 'valor (%)/1');
linea(s, 'valor (%)/1', 'Valor_rec_pct/1');  linea(s, 'W/1', 'por 100 sobre I0/1');  linea(s, 'por 100 sobre I0/1', 'Desperdicio_pct/1');
linea(s, 'I/1', 'mux P/1');  linea(s, 'Q/1', 'mux P/2');  linea(s, 'S_E/1', 'mux P/3');  linea(s, 'S_R/1', 'mux P/4');
linea(s, 'delta/1', 'mux P/5');  linea(s, 'mux P/1', 'P sobre P0/1');  linea(s, 'P sobre P0/1', 'integral de P sobre P0/1');
linea(s, 'integral de P sobre P0/1', 'por 1 sobre tf/1');  linea(s, 'por 1 sobre tf/1', 'IR/1');

%% Nivel superior
bloque(modelo, 'simulink/Sources/Clock', 'Reloj t', [40 95 70 125]);
bloque(modelo, 'simulink/Sinks/Scope', 'Q(t) y X(t)', [1100 120 1140 170], 'NumInputPorts', '2');
bloque(modelo, 'simulink/Sinks/Display', 'Valor recuperado (%)', [1580 280 1700 310]);
bloque(modelo, 'simulink/Sinks/Display', 'Desperdicio (%)', [1580 340 1700 370]);
bloque(modelo, 'simulink/Sinks/Display', 'IR', [1580 400 1700 430]);
nombres_fin = {'E', 'R', 'phi'};
for i = 1:3
    bloque(modelo, 'simulink/Sinks/Terminator', ['fin ' nombres_fin{i}], [1100 520+40*i 1120 540+40*i]);
end
linea(modelo, 'Reloj t/1', [PERT '/1']);
linea(modelo, [PERT '/1'], [MOV '/1']);  linea(modelo, [PERT '/1'], [DEC '/3']);
linea(modelo, [PERT '/2'], [ARR '/1']);
linea(modelo, [ARR '/1'], [CAL '/1']);  linea(modelo, [ARR '/1'], [DEC '/4']);
linea(modelo, [CAL '/1'], [DEC '/1']);  linea(modelo, [CAL '/1'], [INV '/1']);
linea(modelo, [CAL '/1'], [COF '/3']);  linea(modelo, [CAL '/1'], [IND '/5']);  linea(modelo, [CAL '/1'], 'Q(t) y X(t)/1');
linea(modelo, [MOV '/1'], [DEC '/2']);  linea(modelo, [MOV '/1'], 'Q(t) y X(t)/2');
linea(modelo, [DEC '/1'], [MOV '/2']);  linea(modelo, [DEC '/1'], [INV '/2']);  linea(modelo, [DEC '/1'], [IND '/6']);
linea(modelo, [MOV '/3'], [INV '/3']);  linea(modelo, [MOV '/4'], [INV '/4']);
bloque(modelo, 'simulink/Sinks/Terminator', 'fin Y', [600 400 620 420]);
linea(modelo, [MOV '/2'], 'fin Y/1');
linea(modelo, [INV '/1'], [IND '/4']);  linea(modelo, [INV '/2'], 'fin E/1');  linea(modelo, [INV '/3'], 'fin R/1');
linea(modelo, [INV '/4'], [IND '/3']);  linea(modelo, [INV '/5'], [COF '/1']);  linea(modelo, [INV '/6'], [COF '/2']);
linea(modelo, [INV '/7'], 'fin phi/1');
linea(modelo, [COF '/1'], [IND '/1']);  linea(modelo, [COF '/2'], [IND '/2']);
linea(modelo, [IND '/1'], 'Valor recuperado (%)/1');  linea(modelo, [IND '/2'], 'Desperdicio (%)/1');
linea(modelo, [IND '/3'], 'IR/1');
anotar(modelo, sprintf(['DesvioLab — diagrama de bloques del modelo (CLAUDE.md §3). Fresa, D3 nominal, ' ...
    'E2 (usar_regla = 1). Referencia: sim_core (Python).']), [130 20]);

%% Ordenar, guardar y exportar
ordenar(modelo);
for sub = {PERT, ARR, CAL, MOV, DEC, INV, COF, IND}, ordenar([modelo '/' sub{1}]); end
save_system(modelo, fullfile(carpeta, [modelo '.slx']));

dir_web = fullfile(raiz, 'web', 'public', 'img');
dir_doc = fullfile(raiz, 'docs', '02_modelo_matematico', 'figuras');
if ~exist(dir_doc, 'dir'), mkdir(dir_doc); end
print(['-s' modelo], '-dpng', '-r200', fullfile(dir_web, 'diagrama_bloques_simulink.png'));
copyfile(fullfile(dir_web, 'diagrama_bloques_simulink.png'), fullfile(dir_doc, 'diagrama_bloques_simulink.png'));
nombres = {'perturbaciones', 'arrhenius', 'calidad', 'movimiento', 'decision', 'inventario', 'coflujos', 'indicadores'};
subs = {PERT, ARR, CAL, MOV, DEC, INV, COF, IND};
for i = 1:numel(subs)
    print(['-s' modelo '/' subs{i}], '-dpng', '-r200', fullfile(dir_doc, ['simulink_' nombres{i} '.png']));
end
fprintf('Imágenes exportadas en:\n  %s\n  %s\n', dir_web, dir_doc);

%% Simulación de comprobación (opcional): E2 en D3 nominal de la fresa
try
    salida = sim(modelo); %#ok<NASGU>
    fprintf(['Simulación terminada. Compare los Display con sim_core: ' ...
        'simular(ConfigCorrida(producto="fresa", escenario="D3", estrategia="E2", semilla=42, replica=0), nominal=True)\n']);
catch err
    fprintf('El diagrama se exportó, pero la simulación falló: %s\n', err.message);
end

%% Funciones auxiliares
function crear_subsistema(modelo, nombre, entradas, salidas, pos)
    ruta = [modelo '/' nombre];
    add_block('simulink/Ports & Subsystems/Subsystem', ruta, 'Position', pos);
    delete_line(ruta, 'In1/1', 'Out1/1');
    delete_block([ruta '/In1']);
    delete_block([ruta '/Out1']);
    for i = 1:numel(entradas)
        add_block('simulink/Sources/In1', [ruta '/' entradas{i}], 'Position', [20 40*i 50 40*i+14]);
    end
    for i = 1:numel(salidas)
        add_block('simulink/Sinks/Out1', [ruta '/' salidas{i}], 'Position', [1000 40*i 1030 40*i+14]);
    end
end

function bloque(sistema, origen, nombre, pos, varargin)
    add_block(origen, [sistema '/' nombre], 'Position', pos, varargin{:});
end

function fcn(sistema, nombre, expresion, pos)
    add_block('simulink/User-Defined Functions/Fcn', [sistema '/' nombre], 'Expr', expresion, 'Position', pos);
end

function mux(sistema, nombre, n, pos)
    add_block('simulink/Signal Routing/Mux', [sistema '/' nombre], 'Inputs', num2str(n), 'Position', pos);
end

function linea(sistema, desde, hasta)
    add_line(sistema, desde, hasta, 'autorouting', 'on');
end

function anotar(sistema, texto, pos)
    try
        nota = Simulink.Annotation(sistema, texto);
        nota.Position = [pos pos + [600 20]];
    catch
        % Versiones sin Simulink.Annotation por código: se omite la nota
    end
end

function ordenar(sistema)
    try
        Simulink.BlockDiagram.arrangeSystem(sistema);
    catch
        % Sin arrangeSystem (anterior a R2018a): quedan las posiciones fijadas en el script
    end
end
