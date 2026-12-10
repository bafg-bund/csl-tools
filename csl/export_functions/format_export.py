class FormatExport:
    def __init__(self, path_csl, path_out, chrom_method, data_source):
        self.path_csl = path_csl
        self.path_out = path_out
        self.chrom_method = [chrom_method] if isinstance(chrom_method, str) else chrom_method
        self.data_source = [data_source] if isinstance(data_source, str) else data_source

    def export(self):
        raise NotImplementedError("Subclasses should implement this!")
