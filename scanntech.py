from playwright.sync_api import Playwright, sync_playwright, expect
import time
import pandas as pd
import re
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

def generar_reportes(usuarios_procesados, usuarios_salteados, output_dir="reportes"):

    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y_%m_%d_%S")

    df_procesados = pd.DataFrame(list(usuarios_procesados), columns=["documento de identidad", "TOPE", "tope previo"])
    df_salteados = pd.DataFrame(list(usuarios_salteados), columns=["documento de identidad", "TOPE", "tope previo"])

    excel_path = os.path.join(output_dir, f"altas_{timestamp}.xlsx")

    with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
        df_procesados.to_excel(writer, sheet_name='Procesados', index=False)
        df_salteados.to_excel(writer, sheet_name='Salteados', index=False)

    print(f"reportes se encuentran en: {excel_path}")

def validar_cedula_uruguaya(ci_completa: int):

    ci_limpia = "".join(filter(str.isdigit, str(ci_completa)))

    if len(ci_limpia) not in [7, 8]:
        return False

    ci_con_ceros = ci_limpia.zfill(8)
    cuerpo = [int(d) for d in ci_con_ceros[:7]]
    dv_real = int(ci_con_ceros[7])

    # constante de validacion uruguaya
    factores = [2, 9, 8, 7, 6, 3, 4]

    suma_total = sum(d * f for d, f in zip(cuerpo, factores))

    dv_calculado = (10 - (suma_total % 10)) % 10
    return dv_real == dv_calculado


def login_y_navegacion(page) -> None:
    """
    dada una instancia de playwright page hace el login a la pagina de Scanntech usando credenciales de .env

    y navega al apartado de gestion de clientes, donde se dan las altas de cuentas corrientes
    """

    page.goto("https://portal-minoristas.scanntech.com/#/login")
    try:
        campo_email = page.get_by_role("textbox", name="Email")
        campo_clave = page.get_by_role("textbox", name="Contraseña")

        campo_email.click()
        campo_email.fill(os.getenv("EMAIL_SCANNTECH"))
        campo_clave.click()
        campo_clave.fill(os.getenv("PASSWORD_SCANNTECH"))

        page.get_by_role("button", name="Ingresar").click()
        page.wait_for_timeout(200)
        page.locator("div").filter(has_text=re.compile(r"^Administración$")).click()

        page.get_by_role("option", name=" Gestión de Clientes").click()

    except Exception as e:
        print(f"no se pudo hacer el login y/o navegar al apartado clientes {e}")


def buscar_por_cedula(page, ci: int) -> None:
    """
    dada una instancia de playwright page en el sector de gestion de clientes y una cedula ci la inserta en el buscador
    entra al apartado de cuentas corrientes del usuario con cedula = ci
    permite iterar de manera cofiable por una lista valida de cedulas, por lo que agregue un check de cedulas al programa
    """

    try:

        campo_cedula = page.frame_locator("iframe").locator('input.texto-filtro[mask="S{16}"]').nth(3)
        campo_cedula.wait_for(state="visible", timeout=1000)
        campo_cedula.click()
        page.wait_for_timeout(200)
        campo_cedula.fill("")
        campo_cedula.type(str(ci))
        campo_cedula.press("Enter")

    except Exception as e:
        print(f"no se pudo insertar la cedula {ci}: {e}")

def agregar_cuenta_corriente(page, tope: int, ci: int) -> None:
    """
    una vez dentro del menu correcto y verificado que no es un reingreso, se genera una nueva cuenta corriente con credito tope
    """

    try:

        page.frame_locator("iframe").locator("#agregar-cuenta-corriente").click()

        page.wait_for_timeout(1000)

        # como no habian ids unicos para los campos, se navega con el teclado
        page.keyboard.press('ArrowDown')
        page.wait_for_timeout(800)
        page.keyboard.press('Tab')
        page.wait_for_timeout(800)
        page.keyboard.press('p')
        page.wait_for_timeout(800)

        campo_tope = page.frame_locator("iframe").locator('input#input-tope')

        campo_tope.click()
        campo_tope.fill(str(tope))

        page.frame_locator("iframe").locator('button#guardar-agregar-cc').click()
        page.wait_for_timeout(6500)

        page.frame_locator("iframe").locator('button.swal2-confirm').click()

        page.wait_for_timeout(2500)

        page.frame_locator("iframe").locator("#cancelarButton").click()

    except Exception as e:
        print(f"no se puso agregar la cuenta corriente para el usuario {ci}: {e}")

def modificar_cuenta_corriente(page, tope: int, ci: int):
    """
dada una instancia de Playwright page, un tope y una ci, modifica una cuenta corriente existente en caso de ser un reingreso
encuentra el atributo row-id del texto "CC DE LA CASA" y apreta en el row-id-esimo boton de editar. 
verifica ademas que se efectuen cambios, si ni el tope ni el estado cambian, cancela y lo avisa. devuelve bool para saber
si se completo y el tope anterior para la generacion del reporte.
    """

    try: 

        gridcell_cc = page.frame_locator("iframe").locator(
            'div[role="gridcell"]:has-text("CC DE LA CASA")')
        fila = gridcell_cc.locator('xpath=ancestor::div[@role="row"]')
        row_id_cc = fila.get_attribute('row-id')

        page.frame_locator("iframe").locator('app-cuentas-corrientes-button-renderer i.editar-icon').nth(int(row_id_cc)).click()

        page.wait_for_timeout(1500)

        #siempre se abre en el campo tope

        campo_tope = page.frame_locator("iframe").locator('input#input-tope')
        campo_tope.wait_for(state="visible", timeout=2000)
        tope_anterior = int(campo_tope.input_value().replace(" ", ""))

        campo_tope.fill(str(tope))
        page.wait_for_timeout(800)

        # if page.frame_locator("iframe").get_by_text("NO", exact=True).count() > 0 and tope_anterior == tope:
        valor_bloqueada = page.frame_locator("iframe").locator("#input-bloqueada .mat-select-value-text span").inner_text().strip().upper()

        if valor_bloqueada == "NO" and tope_anterior == tope:
            page.frame_locator("iframe").locator("#cancelar-editar-cc").click()
            page.wait_for_timeout(5000)
            print(f"salteando usuario {ci}: tope anterior = tope actual, bloqueo = NO")
            #return value para saber si se agrego correctamente o no, asi agrego a la lista correspondiente para el informe
            return False, tope_anterior
        else:
            #tab para seleccionar "BLOQUEADA"
            page.keyboard.press('Tab')
            page.wait_for_timeout(800)
            #n para seleccionar "NO", idem a como seleccione "Pesos" en crear nueva
            page.keyboard.press('n')
            page.wait_for_timeout(800)
            page.frame_locator("iframe").locator("#guardar-editar-cc").click()
            page.wait_for_timeout(5000)

        page.frame_locator("iframe").locator("button.swal2-confirm.swal2-styled").click()
        page.wait_for_timeout(500)
        print(f"usuario {ci} con tope {tope} fue modificado correctamente")
        return True, tope_anterior

    except Exception as e:
        print(f"se obtuvo un error al procesar usuario {ci}, {tope}: {e}")
        return False, None

def reiniciar_contexto(playwright, browser, context, page):
    """
    cierra y reabre el navegador desde cero, para que un error en la ejecucion no rompa el resto del programa
    """
    try:
        context.close()
        browser.close()
    except:
        pass

    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()

    login_y_navegacion(page)
    page.wait_for_timeout(3000)

    return browser, context, page

def tiene_cc_de_la_casa(page) -> bool:
    """
    verifica si es un reingreso o no
    """
    try:

        page.wait_for_timeout(2000)

        try:
            page.frame_locator("iframe").locator('div[role="gridcell"], .ag-overlay-no-rows-wrapper').first.wait_for(state="visible", timeout=5000)
        except:
            return False

        count = page.frame_locator("iframe").locator(
            'div[role="gridcell"]:has-text("CC DE LA CASA")'
        ).count()

        return count > 0

    except Exception as e:
        print(f"Error verificando CC DE LA CASA: {e}")
        return False



def run(playwright: Playwright) -> None:
    usuarios_salteados = []
    usuarios_procesados = []

    empleados = pd.read_csv('datos/altas.csv', sep=';', skipinitialspace=True) # skipinitialspace en caso de q no haya espacio dsp de las comas, sino ignorarlo
    print(empleados)
    #para acceder a ci en pos i: usuarios.loc[i, "documento de identidad"]
    #para acceder a tope en pos i: usuarios.loc[i, "TOPE"]

    # instanciacion de navegador y pagina
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()

    login_y_navegacion(page)
    time.sleep(5)

    for i in range(len(empleados)):

        ci, tope = empleados.loc[i] 

        # generalizo el chequeo de duplicados
        ya_procesado = any(u[0] == ci and u[1] == tope for u in usuarios_procesados)
        ya_salteado  = any(u[0] == ci and u[1] == tope for u in usuarios_salteados)
        if ya_procesado or ya_salteado:
            print(f"usuario ya procesado. omitiendo")
            continue

        print(f"procesando empleado {i+1}; {ci};  {tope}")
        if not validar_cedula_uruguaya(ci):
            print(f"insertar una cedula uruguaya valida: {ci}")
            # guardo ci, tope nuevo, tope anterior. si no lo puedo buscar agrego None como tope anterior
            usuarios_salteados.append((ci, tope, None)) 
            continue 

        buscar_por_cedula(page, ci)
        page.wait_for_timeout(2000)

        try:
            # entra al submenu de cuentas corrientes
            page.frame_locator("iframe").locator(".mat-focus-indicator.fas.fa-money-check").click()

        except Exception as e:
            if not any(u[0] == ci and u[1] == tope for u in usuarios_salteados):
                usuarios_salteados.append((ci, tope, None))
            print(f"no se pudo acceder al menu de cuentas corrientes de usuario {ci}, reiniciando el codigo {e}")
            browser, context, page = reiniciar_contexto(playwright, browser, context, page)
            page.wait_for_timeout(2000)
            continue

        try:

            page.wait_for_timeout(800)

            if tiene_cc_de_la_casa(page):
                resultado, tope_anterior = modificar_cuenta_corriente(page, tope, ci)
                usuarios_procesados.append((ci, tope, tope_anterior)) if resultado else usuarios_salteados.append((ci, tope, tope_anterior))
                page.frame_locator("iframe").locator("#cancelarButton").click()
                time.sleep(2)
                continue

        except Exception as e:
            if not any(u[0] == ci and u[1] == tope for u in usuarios_salteados):
                usuarios_salteados.append((ci, tope, None))
            print(f"no se pudo retroceder al ver que {ci} es un reingreso: {e}")
            browser, context, page = reiniciar_contexto(playwright, browser, context, page)
            page.wait_for_timeout(2000)
            continue

        agregar_cuenta_corriente(page, tope, ci)
        time.sleep(2)

        print(f"ci: {ci} con tope {tope} procesado correctamente")
        usuarios_procesados.append((ci, tope, None))

    print(f"Usuarios salteados:\n{''.join(f'{ci}, ({tope}) <- {tope_anterior} \n' for ci, tope, tope_anterior in usuarios_salteados) if len(usuarios_salteados) > 0 else 'ninguno'}")
    print(f"Usuarios procesados:\n{''.join(f'{ci}, ({tope}) <- {tope_anterior} \n' for ci, tope, tope_anterior in usuarios_procesados) if len(usuarios_procesados) > 0 else 'ninguno'}")

    generar_reportes(usuarios_procesados, usuarios_salteados)

    context.close()
    browser.close()


with sync_playwright() as playwright:
    run(playwright)