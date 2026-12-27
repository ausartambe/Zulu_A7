#include "../firmware/sparse_image.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct input {
    const unsigned char *data;
    size_t size, offset;
    unsigned int sector[128];
};

static int next_sector(void *context) {
    struct input *input = context;
    if (input->offset + 512 > input->size) return 0;
    memcpy(input->sector, input->data + input->offset, 512);
    input->offset += 512;
    return 1;
}

static unsigned char *read_file(const char *path, size_t *size) {
    FILE *file = fopen(path, "rb");
    if (!file || fseek(file, 0, SEEK_END) != 0) {
        fprintf(stderr, "Cannot open or seek %s\n", path);
        exit(2);
    }
    long length = ftell(file);
    if (length < 0 || fseek(file, 0, SEEK_SET) != 0) exit(2);
    unsigned char *data = malloc((size_t)length + 1);
    if (!data || fread(data, 1, (size_t)length, file) != (size_t)length) exit(2);
    fclose(file);
    *size = (size_t)length;
    return data;
}

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    struct input input = {0};
    size_t expected_size;
    input.data = read_file(argv[1], &input.size);
    unsigned char *expected = read_file(argv[2], &expected_size);
    unsigned char *output = malloc(expected_size + 4);
    if (!output) return 2;
    memset(output, 0xa5, expected_size + 4);
    int ok = sparse_image_load(&input, next_sector, (volatile sparse_u8 *)input.sector,
                               (sparse_u32)input.size, output, (sparse_u32)expected_size, 0);
    int want_ok = argv[3][0] == '1';
    if (ok != want_ok || (ok && memcmp(output, expected, expected_size) != 0) ||
        output[expected_size] != 0xa5) {
        fprintf(stderr, "Sparse loader mismatch: returned %d, expected %d\n", ok, want_ok);
        return 1;
    }
    free((void *)input.data);
    free(expected);
    free(output);
    return 0;
}
