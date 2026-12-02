SELECT DISTINCT l.codMunicipio, l.municipio, l.uf
FROM atendimentoEscolar f JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
ORDER BY l.municipio, l.uf
