class PipelineErro(Exception):
    pass


class ExtracaoErro(PipelineErro):
    pass


class TransformacaoErro(PipelineErro):
    pass


class CargaErro(PipelineErro):
    pass
