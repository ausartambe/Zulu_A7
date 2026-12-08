typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define GPIO       (*(volatile u32 *)0xf0000000u)
#define SPI_CS     (*(volatile u8  *)0xf0000100u)
#define SPI_DATA   (*(volatile u8  *)0xf0000104u)
#define SPI_STATUS (*(volatile u32 *)0xf0000108u)
#define LOAD_ADDR  ((volatile u8 *)0x00004000u)
#define SECTOR     ((volatile u8 *)0x00013000u)

static u16 le16(volatile u8 *p) { return (u16)p[0] | ((u16)p[1] << 8); }
static u32 le32(volatile u8 *p) { return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24); }

static void fail(u32 color) { GPIO = color; for (;;) { } }

static u8 spi(u8 value) {
    SPI_DATA = value;
    u32 retries = 1000000;
    while (SPI_STATUS & 1u) {
        if (--retries == 0) fail(5);
    }
    return SPI_DATA;
}

static void select_card(u8 selected) { SPI_CS = selected ? 0u : 1u; spi(0xff); }

static u8 command(u8 number, u32 argument, u8 crc) {
    u8 response;
    spi((u8)(0x40u | number));
    spi((u8)(argument >> 24));
    spi((u8)(argument >> 16));
    spi((u8)(argument >> 8));
    spi((u8)argument);
    spi(crc);
    for (u32 retry = 0; retry != 16; ++retry) {
        response = spi(0xff);
        if ((response & 0x80u) == 0) return response;
    }
    return 0xff;
}

static u8 acmd41(void) {
    select_card(1); command(55, 0, 0x01); select_card(0);
    select_card(1); u8 response = command(41, 0x40000000u, 0x01); select_card(0);
    return response;
}

static void sd_init(void) {
    u8 r7[4], ocr[4];
    select_card(0);
    for (u32 count = 0; count != 10; ++count) spi(0xff);
    select_card(1); u8 response = command(0, 0, 0x95); select_card(0);
    if (response != 1) fail(1);                 /* red: CMD0 timeout/response */
    select_card(1); response = command(8, 0x1aau, 0x87);
    for (u32 count = 0; count != 4; ++count) r7[count] = spi(0xff);
    select_card(0);
    if (response != 1 || r7[2] != 1 || r7[3] != 0xaa) fail(2);
    for (u32 retry = 0; retry != 4096; ++retry) {
        if (acmd41() == 0) {
            select_card(1); response = command(58, 0, 0x01);
            for (u32 count = 0; count != 4; ++count) ocr[count] = spi(0xff);
            select_card(0);
            if (response != 0 || (ocr[0] & 0xc0u) != 0xc0u) fail(4);
            return;
        }
    }
    fail(4);
}

static void read_sector(u32 lba) {
    select_card(1);
    if (command(17, lba, 0x01) != 0) fail(3);  /* red + green: CMD17 response */
    for (u32 retry = 0; retry != 65536; ++retry) if (spi(0xff) == 0xfe) {
        for (u32 index = 0; index != 512; ++index) SECTOR[index] = spi(0xff);
        spi(0xff); spi(0xff);
        select_card(0);
        return;
    }
    fail(5);                                    /* red + blue: data token timeout */
}

static u32 multiply(u32 left, u32 right) {
    u32 result = 0;
    while (right) { if (right & 1u) result += left; left <<= 1; right >>= 1; }
    return result;
}

static u32 next_cluster(u32 cluster, u32 fat_lba) {
    u32 offset = cluster << 2;
    read_sector(fat_lba + (offset >> 9));
    return le32(SECTOR + (offset & 511u)) & 0x0fffffffu;
}

void boot_main(void) {
    u32 volume_lba = 0, reserved, fats, fat_sectors, first_data, root_cluster, sectors_per_cluster;
    u32 cluster, file_cluster = 0, file_size = 0;
    sd_init();
    read_sector(0);
    if (le16(SECTOR + 510) != 0xaa55u) fail(6); /* green + blue: invalid boot sector or MBR */
    if (le16(SECTOR + 11) != 512u) {
        if ((SECTOR[446 + 4] != 0x0bu && SECTOR[446 + 4] != 0x0cu) || !le32(SECTOR + 446 + 8)) fail(6);
        volume_lba = le32(SECTOR + 446 + 8);
        read_sector(volume_lba);
        if (le16(SECTOR + 510) != 0xaa55u || le16(SECTOR + 11) != 512u) fail(6);
    }
    sectors_per_cluster = SECTOR[13];
    reserved = le16(SECTOR + 14);
    fats = SECTOR[16];
    fat_sectors = le32(SECTOR + 36);
    root_cluster = le32(SECTOR + 44);
    if (!sectors_per_cluster || !fat_sectors || root_cluster < 2) fail(6);
    first_data = volume_lba + reserved + multiply(fats, fat_sectors);

    cluster = root_cluster;
    while (cluster < 0x0ffffff8u && !file_cluster) {
        u32 cluster_lba = first_data + multiply(cluster - 2, sectors_per_cluster);
        for (u32 sector = 0; sector != sectors_per_cluster && !file_cluster; ++sector) {
            read_sector(cluster_lba + sector);
            for (u32 entry = 0; entry != 512; entry += 32) {
                volatile u8 *directory = SECTOR + entry;
                if (directory[0] == 0) break;
                if (directory[0] == 0xe5 || directory[11] == 0x0f) continue;
                if (directory[0] == 'B' && directory[1] == 'O' && directory[2] == 'O' &&
                    directory[3] == 'T' && directory[4] == ' ' && directory[5] == ' ' &&
                    directory[6] == ' ' && directory[7] == ' ' && directory[8] == 'B' &&
                    directory[9] == 'I' && directory[10] == 'N') {
                    file_cluster = ((u32)le16(directory + 20) << 16) | le16(directory + 26);
                    file_size = le32(directory + 28);
                    break;
                }
            }
        }
        if (!file_cluster) cluster = next_cluster(cluster, volume_lba + reserved);
    }
    if (file_cluster < 2 || !file_size || file_size > 0x7000u) fail(6);

    u32 loaded = 0;
    cluster = file_cluster;
    while (loaded < file_size && cluster < 0x0ffffff8u) {
        u32 cluster_lba = first_data + multiply(cluster - 2, sectors_per_cluster);
        for (u32 sector = 0; sector != sectors_per_cluster && loaded < file_size; ++sector) {
            read_sector(cluster_lba + sector);
            for (u32 byte = 0; byte != 512 && loaded < file_size; ++byte) LOAD_ADDR[loaded++] = SECTOR[byte];
        }
        if (loaded < file_size) cluster = next_cluster(cluster, volume_lba + reserved);
    }
    if (loaded != file_size) fail(2);
    GPIO = 0;
    __asm__ volatile ("fence.i" ::: "memory");
    ((void (*)(void))0x00004000u)();
    fail(1);
}