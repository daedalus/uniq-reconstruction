#ifndef UNIQ_H
#define UNIQ_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

typedef struct {
    int count;          // -c flag
    int repeated;        // -d flag
    int all_repeated;    // -D flag
    int unique;          // -u flag
    int ignore_case;     // -i flag
    int skip_fields;     // -f N
    int skip_chars;      // -s N
    int check_chars;     // -w N (0 = no limit)
    int zero_terminated; // -z flag
    int group;           // --group flag
    int group_method;    // 0=separate, 1=prepend, 2=append, 3=both
    int all_repeated_method; // for --all-repeated
} Options;

void parse_args(int argc, char *argv[], Options *opts, char **input_file, char **output_file);
int compare_lines(const char *line1, const char *line2, const Options *opts);
void process_stream(FILE *in, FILE *out, const Options *opts);
char *read_line(FILE *in, int zero_terminated, size_t *len);

#endif
