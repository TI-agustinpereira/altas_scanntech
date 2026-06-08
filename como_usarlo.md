Para correr esta aplicacion, primero arrastrar un excel con los datos en el siguiente formato:

# es importante que esten los titulos textuales, y los valores separados por una coma. 
"documento de identidad","TOPE"
cedula1, tope1
cedula2, tope2
etc

en la carpeta datos, y borrar la anterior. 

apretar los ... en el menu superior, (Archivo, Editar, etc, ...)

apretar Terminal

apretar Nueva Terminal

se va a abrir una terminal en la parte de abajo de la pantalla, esperar a que cargue. si NO aparece un (venv) en verde, 

apretar la terminal, escribir y luego poner enter:

venv/Scripts/Activate

esperara que aparezca el (venv) verde, y finalmente correr le archivo con

python scanntech.py