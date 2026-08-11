from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np
import QuantLib as ql

import data as dt

N = 10000
def str_to_ql(s):
    d = datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
    return ql.Date(d.day, d.month, d.year)

T = ql.Date(2, 1, 1995)
B_val = []
B_val1 = []
Delta = []
fechas_disp = dt.obtener_fechas_disponibles()

fechas_disp_filtradas = [
    f for f in fechas_disp
    if str_to_ql(f) < T - ql.Period(3, ql.Months)
]

bond = ql.ZeroCouponBond(0, ql.TARGET(), N, T)

for k in range(len(fechas_disp_filtradas) - 1):

    val_date_str = fechas_disp_filtradas[k]
    val_date = str_to_ql(val_date_str)

    # Dates to compute Theta
    val_date_str_sig = fechas_disp_filtradas[k + 1]
    val_date_sig = str_to_ql(val_date_str_sig)

    # If val_date or val_date_sig are less than 3 months from T, stop
    # (avoids extrapolating the curve below its first node)
    if val_date_sig > T - ql.Period(3, ql.Months):
        break

    fechas = ( 
        [val_date + ql.Period(3*j ,ql.Months) for j in range(3)] + [val_date + ql.Period(j ,ql.Years) for j in range(1,4)] +
        [val_date + ql.Period(5 ,ql.Years)] + [val_date + ql.Period(7 ,ql.Years)] + [val_date + ql.Period(10 ,ql.Years)]
    )

    fecha_iso = f"{val_date.year()}-{val_date.month():02d}-{val_date.dayOfMonth():02d}"

    # Get the dates to compute Delta
    fecha_iso_sig = f"{val_date_sig.year()}-{val_date_sig.month():02d}-{val_date_sig.dayOfMonth():02d}"
    df_sig = dt.cargar_yield_curve(fecha_iso_sig)
    tiposdf_sig = df_sig[["m3", "m6", "y1", "y2", "y3", "y5", "y7", "y10"]].iloc[0].tolist()

    # Extract the data from the dataframe
    df = dt.cargar_yield_curve(fecha_iso)

    tiposdf = df[["m3", "m6", "y1", "y2", "y3", "y5", "y7", "y10"]].iloc[0].tolist()

    # Skip to the next date if any element in tipos is None
    if any(r is None for r in tiposdf):
        continue

    tipos = [1] + [r / 100 for r in tiposdf]
    tipos_sig = [1] + [r / 100 for r in tiposdf_sig]
    
    # BOND VALUATION
    curve = ql.ZeroCurve(fechas, tipos, ql.Actual360())
    ql.Settings.instance().evaluationDate = val_date
    handle = ql.YieldTermStructureHandle(curve)

    engine = ql.DiscountingBondEngine(handle)
    bond.setPricingEngine(engine)

    B_val.append(bond.NPV())


    # BOND VALUATION AT t+1 TO COMPUTE THETA
    fechas_sig = ( 
        [val_date_sig + ql.Period(3*m, ql.Months) for m in range(3)] 
        + [val_date_sig + ql.Period(m, ql.Years) for m in range(1,4)] 
        + [val_date_sig + ql.Period(5, ql.Years)] 
        + [val_date_sig + ql.Period(7, ql.Years)] 
        + [val_date_sig + ql.Period(10, ql.Years)]
    )

    curve_sig = ql.ZeroCurve(fechas_sig, tipos, ql.Actual360())
    ql.Settings.instance().evaluationDate = val_date_sig
    handle_sig = ql.YieldTermStructureHandle(curve_sig)

    engine_sig = ql.DiscountingBondEngine(handle_sig)
    bond.setPricingEngine(engine_sig)

    B_val1.append(bond.NPV())
    
    # BOND VALUATION FOR THE DELTA CALCULATION
    curve_d = ql.ZeroCurve(fechas, tipos_sig, ql.Actual360())
    ql.Settings.instance().evaluationDate = val_date
    handle_d = ql.YieldTermStructureHandle(curve_d)

    engine_d = ql.DiscountingBondEngine(handle_d)
    bond.setPricingEngine(engine_d)

    B_val_d = bond.NPV()
    Delta.append(B_val_d - B_val[-1])



# PnL CALCULATION
pnl_bruto = [B_val[j+1] - B_val[j] for j in range(len(B_val) - 1)]

# Theta calculation
B_val_vec = np.array(B_val)
B_val1_vec = np.array(B_val1)

Theta = B_val1_vec - B_val_vec

# Compute the residual
residual = np.array(pnl_bruto) - Theta[:-1] - Delta[:-1]

# Compute VaR (retroactively)
var = np.quantile(pnl_bruto, 0.01)
print("VaR = ", var)


# OUTPUTS

# PnL histogram
plt.figure()
plt.hist(pnl_bruto, bins=30, edgecolor="black")
plt.axvline(var, color='red', linestyle='--')
plt.xlabel("PnL")
plt.ylabel("Frecuencia")
plt.title("Distribución del PnL diario")
plt.show()

# Residual histogram
plt.figure()
plt.hist(residual, bins=30, edgecolor="black")
plt.xlabel("Residual")
plt.ylabel("Frecuencia")
plt.title("Distribución del Residual")
plt.show()

# PnL statistics
print("Media del PnL:", np.mean(pnl_bruto))
print("Desviación típica del PnL:", np.std(pnl_bruto))
print("VaR = ", var)

# Residual statistics
print("Media residual:", np.mean(residual))
print("Desviación típica residual:", np.std(residual))

# Theta statistics
print("Media Theta:", np.mean(Theta))
print("Desviación típica Theta:", np.std(Theta))


# Delta statistics
print("Media Delta:", np.mean(Delta))
print("Desviación típica Delta:", np.std(Delta))

# PLOTS
fechas_theta = [str_to_ql(fechas_disp_filtradas[k]) for k in range(len(fechas_disp_filtradas) - 1)]

# Convert ql.Date to Python datetime so matplotlib understands it properly
fechas_plot = [datetime(f.year(), f.month(), f.dayOfMonth()) for f in fechas_theta]

# Time plot - Theta
plt.figure()
plt.plot(fechas_plot, Theta)
plt.xlabel("Fecha")
plt.ylabel("Theta")
plt.title("Evolución de Theta en el tiempo")
plt.show()


# Time plot - Delta
plt.figure()
plt.plot(fechas_plot, Delta)
plt.xlabel("Fecha")
plt.ylabel("Delta")
plt.title("Evolución de Delta en el tiempo")
plt.show()


# Explain
i = int(input(f"¿Qué día quieres consultar? (índice 0 a {len(pnl_bruto)-1}): "))

print(f"Fecha:     {fechas_plot[i]}")
print(f"PnL real:  {pnl_bruto[i]:.4f}")
print(f"Theta:     {Theta[i]:.4f}")
print(f"Delta:     {Delta[i]:.4f}")
print(f"Residual:  {residual[i]:.4f}")
