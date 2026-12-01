"""Especialidades del Anexo 1 del Residentado Médico 2026 de CONAREME."""

FUENTE_CONAREME = (
    'https://www.conareme.org.pe/web/Documentos/Admision2026/'
    'Disposiciones%20Complementarias.pdf#page=10'
)

ESPECIALIDADES_MEDICAS = (
    'Administración y Gestión en Salud',
    'Adolescentología',
    'Anatomía Patológica',
    'Anestesiología',
    'Cardiología',
    'Cirugía de Cabeza, Cuello y Maxilofacial',
    'Cirugía de Tórax y Cardiovascular',
    'Cirugía General',
    'Cirugía Oncológica',
    'Cirugía Pediátrica',
    'Cirugía Plástica',
    'Dermatología',
    'Endocrinología',
    'Gastroenterología',
    'Genética Médica',
    'Geriatría',
    'Ginecología y Obstetricia',
    'Hematología',
    'Inmunología y Alergia',
    'Medicina de Emergencias y Desastres',
    'Medicina de Enfermedades Infecciosas y Tropicales',
    'Medicina del Deporte',
    'Medicina Familiar y Comunitaria',
    'Medicina Física y de Rehabilitación',
    'Medicina Intensiva',
    'Medicina Interna',
    'Medicina Legal',
    'Medicina Nuclear',
    'Medicina Ocupacional y del Medio Ambiente',
    'Medicina Oncológica',
    'Nefrología',
    'Neumología',
    'Neurocirugía',
    'Neurología',
    'Oftalmología',
    'Ortopedia y Traumatología',
    'Otorrinolaringología',
    'Patología Clínica',
    'Pediatría',
    'Psiquiatría',
    'Radiología',
    'Radioterapia',
    'Reumatología',
    'Urología',
)

# Opción para profesionales que ejercen medicina general.
AREAS_MEDICAS = ('Medicina general', *ESPECIALIDADES_MEDICAS)


def separar_especialidades(valor):
    """Lee el formato actual y el texto separado por comas de versiones anteriores."""
    if ';' in valor:
        partes = valor.split(';')
    else:
        # Esta denominación contiene una coma que forma parte de su nombre.
        nombre = 'Cirugía de Cabeza, Cuello y Maxilofacial'
        partes = valor.replace(nombre, nombre.replace(',', '\x00')).split(',')
    return list(dict.fromkeys(
        parte.strip().replace('\x00', ',') for parte in partes if parte.strip()
    ))
