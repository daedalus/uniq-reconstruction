#include "uniq.h"

void print_usage(const char *prog) {
    fprintf(stderr, "Usage: %s [OPTION]... [INPUT [OUTPUT]]\n", prog);
    fprintf(stderr, "Filter adjacent matching lines from INPUT (or standard input),\n");
    fprintf(stderr, "writing to OUTPUT (or standard output).\n\n");
    fprintf(stderr, "  -c, --count           prefix lines by the number of occurrences\n");
    fprintf(stderr, "  -d, --repeated        only print duplicate lines, one for each group\n");
    fprintf(stderr, "  -D                    print all duplicate lines\n");
    fprintf(stderr, "      --all-repeated[=METHOD]  like -D, but allow separating groups\n");
    fprintf(stderr, "  -f, --skip-fields=N   avoid comparing the first N fields\n");
    fprintf(stderr, "      --group[=METHOD]  show all items, separating groups\n");
    fprintf(stderr, "  -i, --ignore-case     ignore differences in case when comparing\n");
    fprintf(stderr, "  -s, --skip-chars=N    avoid comparing the first N characters\n");
    fprintf(stderr, "  -u, --unique          only print unique lines\n");
    fprintf(stderr, "  -z, --zero-terminated     line delimiter is NUL, not newline\n");
    fprintf(stderr, "  -w, --check-chars=N   compare no more than N characters in lines\n");
    fprintf(stderr, "      --help        display this help and exit\n");
    fprintf(stderr, "      --version     output version information and exit\n");
}

void print_version() {
    fprintf(stderr, "uniq (reimplementation) 1.0\n");
}

int get_number_arg(const char *arg, const char *flag) {
    char *endptr;
    long val = strtol(arg, &endptr, 10);
    if (*endptr != '\0' || val < 0) {
        fprintf(stderr, "uniq: invalid number for %s: '%s'\n", flag, arg);
        exit(1);
    }
    return (int)val;
}

void parse_args(int argc, char *argv[], Options *opts, char **input_file, char **output_file) {
    memset(opts, 0, sizeof(Options));
    *input_file = NULL;
    *output_file = NULL;
    
    int i = 1;
    while (i < argc) {
        char *arg = argv[i];
        
        if (strcmp(arg, "--help") == 0) {
            print_usage(argv[0]);
            exit(0);
        } else if (strcmp(arg, "--version") == 0) {
            print_version();
            exit(0);
        } else if (strcmp(arg, "-c") == 0 || strcmp(arg, "--count") == 0) {
            opts->count = 1;
        } else if (strcmp(arg, "-d") == 0 || strcmp(arg, "--repeated") == 0) {
            opts->repeated = 1;
        } else if (strcmp(arg, "-D") == 0) {
            opts->all_repeated = 1;
        } else if (strncmp(arg, "--all-repeated", 14) == 0) {
            opts->all_repeated = 1;
            if (arg[14] == '=') {
                if (strcmp(arg + 15, "none") == 0) opts->all_repeated_method = 0;
                else if (strcmp(arg + 15, "prepend") == 0) opts->all_repeated_method = 1;
                else if (strcmp(arg + 15, "separate") == 0) opts->all_repeated_method = 2;
                else if (strcmp(arg + 15, "append") == 0) opts->all_repeated_method = 3;
            }
        } else if (strcmp(arg, "-f") == 0 || strcmp(arg, "--skip-fields") == 0) {
            i++;
            if (i >= argc) { fprintf(stderr, "uniq: option requires an argument -- 'f'\n"); exit(1); }
            opts->skip_fields = get_number_arg(argv[i], "-f");
        } else if (strncmp(arg, "--skip-fields=", 14) == 0) {
            opts->skip_fields = get_number_arg(arg + 14, "--skip-fields");
        } else if (strncmp(arg, "-f", 2) == 0 && arg[1] != '\0' && arg[2] != '\0') {
            opts->skip_fields = get_number_arg(arg + 2, "-f");
        } else if (strcmp(arg, "--group") == 0) {
            opts->group = 1;
        } else if (strncmp(arg, "--group=", 8) == 0) {
            opts->group = 1;
            if (strcmp(arg + 8, "separate") == 0) opts->group_method = 0;
            else if (strcmp(arg + 8, "prepend") == 0) opts->group_method = 1;
            else if (strcmp(arg + 8, "append") == 0) opts->group_method = 2;
            else if (strcmp(arg + 8, "both") == 0) opts->group_method = 3;
        } else if (strcmp(arg, "-i") == 0 || strcmp(arg, "--ignore-case") == 0) {
            opts->ignore_case = 1;
        } else if (strcmp(arg, "-s") == 0 || strcmp(arg, "--skip-chars") == 0) {
            i++;
            if (i >= argc) { fprintf(stderr, "uniq: option requires an argument -- 's'\n"); exit(1); }
            opts->skip_chars = get_number_arg(argv[i], "-s");
        } else if (strncmp(arg, "--skip-chars=", 13) == 0) {
            opts->skip_chars = get_number_arg(arg + 13, "--skip-chars");
        } else if (strcmp(arg, "-u") == 0 || strcmp(arg, "--unique") == 0) {
            opts->unique = 1;
        } else if (strcmp(arg, "-z") == 0 || strcmp(arg, "--zero-terminated") == 0) {
            opts->zero_terminated = 1;
        } else if (strcmp(arg, "-w") == 0 || strcmp(arg, "--check-chars") == 0) {
            i++;
            if (i >= argc) { fprintf(stderr, "uniq: option requires an argument -- 'w'\n"); exit(1); }
            opts->check_chars = get_number_arg(argv[i], "-w");
        } else if (strncmp(arg, "--check-chars=", 14) == 0) {
            opts->check_chars = get_number_arg(arg + 14, "--check-chars");
        } else if (arg[0] == '-') {
            fprintf(stderr, "uniq: invalid option -- '%c'\n", arg[1]);
            fprintf(stderr, "Try 'uniq --help' for more information.\n");
            exit(1);
        } else {
            // Positional argument
            if (*input_file == NULL) {
                *input_file = arg;
            } else if (*output_file == NULL) {
                *output_file = arg;
            } else {
                fprintf(stderr, "uniq: extra operand '%s'\n", arg);
                exit(1);
            }
        }
        i++;
    }
}

int main(int argc, char *argv[]) {
    Options opts;
    char *input_file = NULL;
    char *output_file = NULL;
    
    parse_args(argc, argv, &opts, &input_file, &output_file);
    
    FILE *in = stdin;
    FILE *out = stdout;
    
    if (input_file != NULL) {
        in = fopen(input_file, "rb");
        if (in == NULL) {
            fprintf(stderr, "uniq: %s: No such file or directory\n", input_file);
            return 1;
        }
    }
    
    if (output_file != NULL) {
        out = fopen(output_file, "wb");
        if (out == NULL) {
            fprintf(stderr, "uniq: %s: Permission denied\n", output_file);
            return 1;
        }
    }
    
    process_stream(in, out, &opts);
    
    if (in != stdin) fclose(in);
    if (out != stdout) fclose(out);
    
    return 0;
}
