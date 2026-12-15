def resumo(r):
    a, b, c = r['cortes_W'][1:], r['cortes_chapa'], r['faixas_chapa']
    def maximo(lista, campo):
        return max(p[campo] for p in lista)
    local = max(c, key=lambda p:p['U_sigma_local_ref'])
    return dict(id=r['id'], caso=r['caso'],malha=r['malha'],t_mm=r['t_mm'],
                perna_mm=r['perna_mesas_mm'], contato=r['contato'], haste=r['tipo'],
                W_partes_Ut_ref=maximo(a,'U_tracao_ref'),
                W_partes_Uc_ref=maximo(a,'U_compressao_escoamento_ref'),
                W_partes_Uv=maximo(a,'U_cisalhamento'),
                W_partes_Usigma_ref=maximo(a,'U_sigma_linear_ref'),
                W_Usigma_local_ref=maximo(r['locais_W'],'U_sigma_local_ref'),
                W_Utau_local_ref=maximo(r['locais_W'],'U_tau_local_ref'),
                chapa_Uv=maximo(b,'U_cisalhamento'), chapa_Usigma_ref=maximo(b,'U_sigma_linear_ref'),
                faixa_Ut_ref=maximo(c,'U_tracao_ref'),
                faixa_Uc_ref=maximo(c,'U_compressao_escoamento_ref'),
                faixa_Uv=maximo(c,'U_cisalhamento'),
                faixa_Usigma_ref=maximo(c,'U_sigma_linear_ref'),
                faixa_Utau_local_ref=maximo(c,'U_tau_local_ref'),
                faixa_Usigma_local_ref=local['U_sigma_local_ref'],
                local=local['secao'], s_mm=local['s_critico_mm'], face=local['face_critica'],
                W_erro_F_N=r['equilibrio_W']['residuo_F_N'],
                W_erro_M_Nmm=r['equilibrio_W']['residuo_M_Nmm'],
                chapa_erro_F_N=maximo(b,'residuo_nodal_F_N'),
                chapa_erro_M_Nmm=maximo(b,'residuo_nodal_M_Nmm'),
                haste_R09_ref=r.get('haste_R09_ref'), automatico=False)
