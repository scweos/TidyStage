#import <Foundation/Foundation.h>
#include <Python.h>

static void check(PyStatus s) {
    if (PyStatus_Exception(s))
        Py_ExitStatusException(s);
}
int main(int argc, char **argv) {
    @autoreleasepool {
        NSString *bin = [[NSProcessInfo processInfo] arguments].firstObject;
        NSString *contents =
            [[bin stringByDeletingLastPathComponent] stringByDeletingLastPathComponent];
        PyConfig cfg;
        PyConfig_InitIsolatedConfig(&cfg);
        cfg.site_import = 0;
        cfg.write_bytecode = 0;
        cfg.module_search_paths_set = 1;
        cfg.buffered_stdio = 0;
        check(PyConfig_SetBytesString(&cfg, &cfg.program_name, argv[0]));
        check(PyConfig_SetBytesString(&cfg, &cfg.home, contents.fileSystemRepresentation));
        for (NSString *relative in
             @[ @"Frameworks", @"Resources/stdlib.zip", @"Resources/engine.pyz" ]) {
            NSString *path = [contents stringByAppendingPathComponent:relative];
            wchar_t *wide = Py_DecodeLocale(path.fileSystemRepresentation, NULL);
            if (!wide)
                return 2;
            check(PyWideStringList_Append(&cfg.module_search_paths, wide));
            PyMem_RawFree(wide);
        }
        check(PyConfig_SetString(&cfg, &cfg.run_module, L"worker"));
        check(Py_InitializeFromConfig(&cfg));
        PyConfig_Clear(&cfg);
        return Py_RunMain();
    }
}