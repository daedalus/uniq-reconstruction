#include "uniq.h"

#define MAX_LINE 1048576  // 1MB max line length

char *read_line(FILE *in, int zero_terminated, size_t *len) {
    static char buffer[MAX_LINE];
    int delim = zero_terminated ? '\0' : '\n';
    size_t i = 0;
    int c;
    
    while ((c = fgetc(in)) != EOF && c != delim) {
        if (i < MAX_LINE - 1) {
            buffer[i++] = (char)c;
        }
    }
    
    if (c == EOF && i == 0) return NULL;
    
    buffer[i] = '\0';
    *len = i;
    return buffer;
}

int compare_lines(const char *line1, const char *line2, const Options *opts) {
    if (!line1 || !line2) return 0;
    
    // Skip fields first
    const char *p1 = line1;
    const char *p2 = line2;
    
    for (int i = 0; i < opts->skip_fields; i++) {
        // Skip non-blank
        while (*p1 && (*p1 != ' ' && *p1 != '\t')) {
            if (*p1) p1++;
        }
        while (*p2 && (*p2 != ' ' && *p2 != '\t')) {
            if (*p2) p2++;
        }
        // Skip blanks
        while (*p1 == ' ' || *p1 == '\t') p1++;
        while (*p2 == ' ' || *p2 == '\t') p2++;
    }
    
    // Skip chars
    p1 += opts->skip_chars;
    p2 += opts->skip_chars;
    
    // Compare
    int limit = opts->check_chars;
    int count = 0;
    
    while (*p1 && *p2) {
        char c1 = opts->ignore_case ? tolower(*p1) : *p1;
        char c2 = opts->ignore_case ? tolower(*p2) : *p2;
        
        if (c1 != c2) return 0;
        
        p1++; p2++;
        count++;
        
        if (limit > 0 && count >= limit) break;
    }
    
    // Check if we reached limit or both strings ended
    if (limit > 0 && count >= limit) return 1;
    
    // If one string continues and other doesn't, they're different
    if (*p1 && !*p2) return 0;
    if (!*p1 && *p2) return 0;
    
    return 1;
}

typedef struct {
    char *line;
    size_t len;
} LineEntry;

void print_line(FILE *out, const char *line, int zero_terminated) {
    fprintf(out, "%s", line);
    if (zero_terminated) {
        fputc('\0', out);
    } else {
        fputc('\n', out);
    }
}

void print_group(FILE *out, LineEntry *group, int group_size, const Options *opts, int is_first_group) {
    int is_duplicate = group_size > 1;
    
    // Handle prepend separator (before group)
    if (opts->group) {
        if (opts->group_method == 1) {  // prepend only
            // Always prepend blank line before groups (including first)
            fprintf(out, "\n");
        } else if (opts->group_method == 3) {  // both
            // Only prepend before first group (append handles separation for rest)
            if (is_first_group) {
                fprintf(out, "\n");
            }
        } else if (opts->group_method == 0 || opts->group_method == 2) {
            // separate (default) or append: prepend only between groups
            if (!is_first_group) {
                fprintf(out, "\n");
            }
        }
    }
    
    // Print lines in group
    int num_to_print = group_size;
    
    // If not --group and not -D, just print first line
    if (!opts->group && !opts->all_repeated) {
        num_to_print = 1;
    }
    
    for (int i = 0; i < num_to_print; i++) {
        if (opts->count) {
            fprintf(out, "%7d ", group_size);
        }
        print_line(out, group[i].line, opts->zero_terminated);
    }
    
    // Handle append separator (after group)
    if (opts->group) {
        if (opts->group_method == 2 || opts->group_method == 3) {  // append or both
            fprintf(out, "\n");
        }
    }
}

void process_stream(FILE *in, FILE *out, const Options *opts) {
    LineEntry *group = malloc(sizeof(LineEntry) * 10000);
    int group_size = 0;
    char *curr_line = NULL;
    size_t curr_len = 0;
    int first_group = 1;
    
    while ((curr_line = read_line(in, opts->zero_terminated, &curr_len)) != NULL) {
        if (group_size == 0) {
            // First line
            group[0].line = malloc(curr_len + 1);
            memcpy(group[0].line, curr_line, curr_len + 1);
            group[0].len = curr_len;
            group_size = 1;
        } else if (compare_lines(group[0].line, curr_line, opts)) {
            // Same as first line in group
            group = realloc(group, sizeof(LineEntry) * (group_size + 1));
            group[group_size].line = malloc(curr_len + 1);
            memcpy(group[group_size].line, curr_line, curr_len + 1);
            group[group_size].len = curr_len;
            group_size++;
        } else {
            // Different - output current group
            int is_duplicate = group_size > 1;
            int should_print = 0;
            
            if (opts->all_repeated) {
                should_print = is_duplicate;
            } else if (opts->repeated) {
                should_print = is_duplicate;
            } else if (opts->unique) {
                should_print = !is_duplicate;
            } else {
                should_print = 1;
            }
            
            if (should_print) {
                // For --all-repeated, add separator between groups only if method is prepend or separate
                if (opts->all_repeated && !first_group && opts->all_repeated_method > 0) {
                    int method = opts->all_repeated_method;
                    if (method == 1 || method == 2) {  // prepend or separate
                        fprintf(out, "\n");
                    }
                }
                print_group(out, group, group_size, opts, first_group);
                first_group = 0;
            }
            
            // Free old group
            for (int i = 0; i < group_size; i++) {
                free(group[i].line);
            }
            
            // Start new group
            group[0].line = malloc(curr_len + 1);
            memcpy(group[0].line, curr_line, curr_len + 1);
            group[0].len = curr_len;
            group_size = 1;
        }
    }
    
    // Output last group
    if (group_size > 0) {
        int is_duplicate = group_size > 1;
        int should_print = 0;
        
        if (opts->all_repeated) {
            should_print = is_duplicate;
        } else if (opts->repeated) {
            should_print = is_duplicate;
        } else if (opts->unique) {
            should_print = !is_duplicate;
        } else {
            should_print = 1;
        }
        
        if (should_print) {
            // For --all-repeated, add separator between groups only if method is not 'none'
            if (opts->all_repeated && !first_group && opts->all_repeated_method != -1) {
                int method = opts->all_repeated_method;
                if (method == 1 || method == 2) {  // prepend or separate
                    fprintf(out, "\n");
                }
            }
            print_group(out, group, group_size, opts, first_group);
        }
        
        for (int i = 0; i < group_size; i++) {
            free(group[i].line);
        }
    }
    
    free(group);
}
