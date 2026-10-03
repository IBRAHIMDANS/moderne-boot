import docs
import fonts
import grub_styles
import plymouth
import refind


def main():
    fonts.build_fonts()
    grub_styles.build_grub()
    refind.build_refind()
    plymouth.build_plymouth()
    docs.build_previews()


if __name__ == "__main__":
    main()
