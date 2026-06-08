
Este programa busca solucionar el problema de CyB (Compensaciones y Beneficios) siguiente:

Todos los 21 de cada mes, sea laboral o no laboral, hay que realizar la carga de altas de empleados que terminaron su período de aprobación en el último mes. Dado un excel que genera Jime, busca a los empleados uno por uno usando como clave [cedula], apretando el mismo boton siempre y dando un alta de Crédito de la Casa, siempre en Pesos, y un monto dado en el Excel.

La idea es la siguiente:

    El programa está autocontenido en el archivo scanntech.py: este hace la lectura del csv que se guarda en el directorio /datos y genera un dataframe de pandas con tuplas ("documento de identidad", "TOPE"). El código entra a la página de scanntech, se logguea con mi usuario (agupereira@tiendainglesa.com.uy, Hola123!) y navega hasta la ventana de Gestión de Clientes. Ahí dentro itera sobre el df, busca la cedula[i] y agrega el Crédito de la Casa. En caso de que la persona ya tenga un Crédito de la Casa (reingreso) se modifica el tope que tenia. Todo queda registrado en un excel con las columnas cedula, tope y tope anterior, en la carpeta reportes con el nombre altas_año_mes_fecha.

Modo de uso:

    El excel que genera Jime tiene que copiar y pegarse en el archivo /datos/altas.csv siguiendo el formato de un CSV:

    Tiene que ser textual a como sigue: despues de cada entrada enter, datos en fila separados por coma (,)
    (no importa si es con o sin espacio entre ci y tope: 45922275, 3000 VALIDO; 45922275,3000 TMB VALIDO)

        documento de identidad, TOPE
        45922275, 3000
        66740975, 3000
        57185859, 3000
        51858117, 3000

    Una vez populado el csv, apretar ctrl + s y correr el archivo. Para correrlo hay que abrir terminal (si no viene abierta, ... en File Edit Seleccion View Go ..., Terminal, New Terminal), luego, se activa la venv y aparece (venv) en verde a la izquierda de la ruta (si no aparece, correr venv/Scripts/activate), una vez abierta la venv, correr en terminal el siguiente comando: 
    python scanntech.py

Usa:    interpreter python 3.14 64 bit
        vs code 
        playwright
        pandas

